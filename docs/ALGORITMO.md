# Como o Orbe gera uma grade de horários

## 1. Entrada humana e comunicação com o motor

O professor declara disponibilidade. A coordenação cadastra cursos, turmas, disciplinas e slots e define alocações `professor + disciplina + turma + aulas_semana`. Não existe decisão automática sobre quem leciona uma disciplina.

A interface usa `api.generate` → `POST /api/execucoes/gerar/`, informando o período ativo. O backend identifica o solicitante pela sessão, valida o payload e chama `executar_geracao_via_api`. No fluxo normal, `executar_geracao_horario` lê o banco e constrói a instância. A API também preserva o fluxo legado que recebe coleções de dados e o cenário demonstrativo quando o payload não contém cadastros.

A geração é síncrona e inicia do zero a cada chamada. Não reaproveita cromossomos anteriores. A instância do motor é independente do Django e do frontend.

## 2. Representação

| Estrutura em `core/dominio.py` | Conteúdo |
|---|---|
| Slot | ID, dia, turno, início e duração em minutos |
| Professor | ID, nome e conjunto imutável de IDs de slots disponíveis |
| Disciplina | ID e nome |
| Turma | ID, nome, curso e turno |
| Alocacao | ID, professor, disciplina, turma e carga semanal em número de aulas |
| Aula | Unidade da alocação, índice e tupla dos índices de slots permitidos |
| InstanciaTimetabling | Tuplas de slots, professores, disciplinas, turmas e alocações |
| ContextoExecucao | Aulas expandidas, índices e posições dos slots por bloco dia/turno |
| ResultadoOtimizacao | Grade, métricas, duração e históricos de custo AG/SA |

Não existe entidade Sala nem restrição de capacidade de sala. `qtd_alunos` é um dado da turma no banco, mas não participa da otimização. Vínculos professor/disciplina e preferências ordinais existem no banco; a habilitação e a escolha do professor são decisões humanas anteriores.

## 3. Slots e validação prévia

No banco, Slot associa um dia a PeriodoAula (turno, ordem, início e duração). O motor admite segunda a sábado e manhã/tarde/noite. Os slots não podem se sobrepor no mesmo dia, inclusive entre turnos.

Para cada alocação, o domínio permitido é:

```text
slots_permitidos = disponibilidade_do_professor ∩ slots_do_turno_da_turma
```

`validador.py` verifica referências, carga positiva, existência de slots/alocações e disponibilidade compatível. Também compara carga total com disponibilidade por professor, por professor/turno e capacidade da turma. O excesso gera uma mensagem de domínio antes da busca. Essas verificações não detectam toda combinação impossível: duas cargas individualmente compatíveis podem disputar os mesmos slots.

## 4. Distribuição das disciplinas

Uma alocação de três aulas gera três objetos Aula, cada um ocupando exatamente um slot. A duração do slot define o tempo de cada aula; a carga não é convertida de horas-relógio. O cromossomo `[2, 0, 4]` significa que as aulas 0, 1 e 2 usam, respectivamente, os slots de índices 2, 0 e 4.

O algoritmo pode concentrar aulas em um dia. Não há regra de dispersão uniforme da disciplina na semana, máximo diário ou aulas obrigatoriamente geminadas. Não existe horário preferencial no objetivo. A opção visual antiga de horário preferencial foi retirada porque sua gravação não tinha efeito no fluxo da interface; a preferência de disciplinas do banco foi preservada como recurso separado.

## 5. Identificação e tratamento de conflitos

`avaliador.py` conta ocupações por `(professor, slot)` e `(turma, slot)`. Cada aula além da primeira em uma chave incrementa um conflito. Confere também se o slot pertence ao domínio permitido da aula.

O gerador guloso tenta slots sem ocupação do professor e da turma; se nenhum estiver livre, escolhe um permitido mesmo com conflito temporário. O AG e o SA recebem a avaliação dessas violações e tentam reduzi-las. A função `identificar_aulas_em_conflito` orienta mutações e movimentos para aulas problemáticas.

O backend não publica uma solução conflitante: só grava aulas de resultado considerado válido. As unicidades do banco por execução/professor/slot e execução/turma/slot constituem proteção adicional. Uma falha de busca cria uma execução FALHA com diagnóstico, sem inserir sua grade.

## 6. Restrições obrigatórias

- Não haver duas aulas do mesmo professor no mesmo slot.
- Não haver duas aulas da mesma turma no mesmo slot.
- Cada aula ocorrer dentro da disponibilidade docente e do turno da turma.
- Cada unidade da carga semanal ser representada e posicionada uma vez; isso é garantido pela construção e pelo tamanho preservado dos cromossomos.
- Referências e slots válidos, sem sobreposição, são condições de entrada.

O avaliador mede explicitamente as três primeiras violações. A auditoria adicional desta entrega verifica separadamente a cardinalidade da carga, referências, disponibilidade e unicidade, sem tratar apenas o retorno `valida=True` como prova suficiente.

## 7. Restrições desejáveis

Para cada professor e cada turma, as aulas são agrupadas por dia e turno. Conta-se quantos slots cadastrados ficam vazios entre a primeira e a última ocupação. Não se penaliza tempo antes da primeira ou depois da última aula nem a pausa entre manhã e noite.

Exemplo: posições ocupadas `[0, 2, 3]` implicam uma janela na posição 1. Posições `[0, 1]` não têm janela, mesmo que exista um intervalo de recreio em minutos entre os dois slots.

Não há penalidade de preferência de disciplina, balanceamento entre dias, salas, deslocamento ou limite diário.

## 8. Qualidade e função objetivo

```text
H = conflitos_professor + conflitos_turma + fora_disponibilidade
C = 10000 × H + 10 × janelas_professor + 10 × janelas_turma
```

Minimiza-se C diretamente. Não há função de fitness inversa ou avaliação por rede neural. Uma grade com C=260 e H=0 é válida, com 26 janelas; não é uma falha. Uma grade com H>0 é rejeitada, independentemente do custo comparativo.

O peso 10000 oferece prioridade prática às regras obrigatórias nas instâncias avaliadas, mas não equivale a comparação lexicográfica em tamanhos ilimitados. O serviço ainda exige H=0 para aceitar o resultado. Não foi alterada a função objetivo original.

## 9. Busca e escolha da melhor solução

### Algoritmo genético (`genetico.py`)

| Parâmetro | Padrão |
|---|---:|
| População | 40 |
| Inicialização gulosa aleatorizada | 70% (28 indivíduos) |
| Inicialização aleatória | 30% (12 indivíduos) |
| Máximo de gerações | 60 |
| Torneio | 3 candidatos |
| Crossover uniforme | Probabilidade 0,85 |
| Mutação por indivíduo | Probabilidade 0,25 |
| Elitismo | 3 indivíduos |

A ordem das aulas na construção gulosa é embaralhada. O torneio seleciona o menor custo entre candidatos sorteados. Crossover troca a origem dos genes de dois pais com probabilidade 0,5 em cada posição. A mutação move uma aula para outro slot permitido e, havendo conflitos, prioriza uma aula conflitante com probabilidade 0,8. Elitismo conserva os três melhores e o algoritmo mantém a melhor solução global visitada.

### Simulated Annealing (`simulated_annealing.py`)

Começa no melhor indivíduo do AG se seu custo for positivo. Propõe troca entre aulas com probabilidade 0,35; se não encontra troca compatível, tenta mover uma aula. A escolha de aulas também favorece conflitos.

Uma melhora ou empate é aceito. Uma piora de delta pode ser aceita com probabilidade `exp(-delta/T)`, permitindo sair de uma região de soluções localmente boas. O melhor cromossomo visitado é guardado separadamente da solução corrente e é esse melhor que é retornado.

## 10. Encerramento, persistência e limites

AG: termina ao atingir custo zero ou completar as gerações. SA: temperatura começa em 400, é multiplicada por 0,985 por etapa, com 12 tentativas em cada etapa, até ficar <=0,5 ou atingir custo zero. Não há timeout rígido em segundos, prova de ótimo ou busca exaustiva.

`motor.py` converte o cromossomo em ItemGrade e informa métricas, tempo e históricos. O serviço grava métricas e um snapshot JSON da grade, além das relações AulaAgendada. Os históricos de custo ficam no resultado em memória, não são persistidos pelo serviço original. A auditoria adicional registra custos inicial/final em JSON de validação.

Falha da validação prévia indica uma impossibilidade conhecida. Falha em eliminar conflitos após AG/SA significa somente que a configuração de busca não encontrou uma solução válida. O texto da interface foi ajustado para não tratar toda falha heurística como prova de inviabilidade.

## Exemplo executado, entrada até resultado

Instância criada em `scripts/verificar_motor.py`, função `exemplo`, semente 42:

| Slot | Dia | Início | Duração |
|---|---|---|---:|
| S1 | Segunda | 08:00 | 50 min |
| S2 | Segunda | 08:50 | 50 min |
| S3 | Segunda | 09:40 | 50 min |

Ana/P1 e Bruno/P2 estão disponíveis nos três slots. A turma T1 é 1º Ano A, turno manhã. Alocações humanas: A1 = Ana + Matemática/D1 + T1 + 2 aulas; A2 = Bruno + História/D2 + T1 + 1 aula.

1. Validação encontra três slots compatíveis, carga da turma 3/3 e cargas docentes 2/3 e 1/3.
2. A1 vira duas aulas e A2 uma aula. Os três genes podem usar índices 0, 1 ou 2.
3. Na população inicial, uma solução de custo zero já é encontrada. O AG conserva a melhor. O motor dispensa o SA porque não há custo a reduzir.
4. Resultado retornado e auditado:

| Dia | Horário | Professor | Disciplina | Turma |
|---|---|---|---|---|
| Segunda | 08:00–08:50 | Bruno | História | 1º Ano A |
| Segunda | 08:50–09:40 | Ana | Matemática | 1º Ano A |
| Segunda | 09:40–10:30 | Ana | Matemática | 1º Ano A |

Contagem: 2 aulas de A1, 1 de A2; nenhum choque docente/turma; nenhuma aula fora da disponibilidade; nenhuma janela; C=0. A repetição com mesma instância e semente reproduziu a grade. Tempo observado: 0,0024 s, dependente de máquina e carga.

Para observar o papel efetivo do SA, no cenário de referência com semente 42 o custo caiu de 90.500 na população inicial para 20.490 após AG e 260 após SA. A solução final tinha zero conflitos obrigatórios, 22 janelas docentes e 4 de turmas. Portanto, nesse cenário o refinamento resolveu conflitos remanescentes, além de melhorar janelas.
