# Diagnóstico da base original — 02/12/2026

Análise realizada antes das alterações no código. Origem: `timetabling_V0.2-main.zip`, 65 arquivos, sem banco de dados ou histórico Git. O manifesto `original-sha256.json` permite comparar cada arquivo original. O projeto Adapta da pasta superior não faz parte desta entrega.

## Tecnologias e arquitetura

- Python; requirements: Django 6.1.3, Django REST Framework 3.18.3, asgiref 3.13.0, sqlparse 0.6.1, tzdata 2026.6.
- React/React DOM 19.3.1, TypeScript 7.0.2, Vite 6.4.6, plugin React 5.2.0 e Lucide 0.468.0, conforme lockfile. Manifesto usa vários `latest`, prejudicando instalações sem lockfile.
- SPA React sem roteador externo. `App.tsx` coordena sessão, navegação, estado, operações e exportação. Componentes separados em auth, layout, modals, shared, ui e views.
- `shared/api.ts` usa fetch e JSON. Proxy Vite `/api` → Django na porta 8000.
- `ui.py` adapta linhas planas da interface ao ORM; `views.py`/`serializers.py` oferecem recursos REST. `services.py` converte ORM ou payload legado para dataclasses do motor e persiste resultados.
- SQLite `db.sqlite3`, migração `0001_initial`, chaves estrangeiras, unicidades, CHECK, PROTECT, transações, WAL e synchronous NORMAL. O SQL em docs é referência, não o mecanismo de instalação.
- `core/` é independente do Django: domínio, validação, avaliação, AG, SA e orquestração. `benchmarks/` contém cenários sintéticos; `tests/` contém 13 testes originais.

## Módulos e funcionalidades

16 entidades: Usuario, Professor, Disciplina, ProfessorDisciplina, Curso, CursoDisciplina, Turma, PeriodoLetivo, PeriodoAula, Slot, Disponibilidade, Alocacao, PreferenciaDisciplina, ExecucaoGeracao, AulaAgendada e DiagnosticoInviabilidade.

Telas: primeiro administrador, login por perfil, dashboard, grade semanal, alocações, disponibilidade por turno, estrutura acadêmica, slots e usuários. Cadastro/edição/exclusão de registros usa `/api/ui/registros/<section>/[<id>/]`; contas usam `/api/ui/contas/`; disponibilidade usa PUT `/api/ui/disponibilidade/`. Estado completo: GET `/api/ui/estado/`. Login: POST `/api/ui/login/`.

Recursos REST: `/api/usuarios/`, `professores/`, `disciplinas/`, `professores-disciplinas/`, `periodos-letivos/`, `cursos/`, `cursos-disciplinas/`, `turmas/`, `periodos-aula/`, `slots/`, `disponibilidades/`, `alocacoes/`, `preferencias-disciplinas/`, `execucoes/`, `aulas-agendadas/`, `diagnosticos/`. Os três últimos são somente leitura; POST `/api/execucoes/gerar/` dispara geração síncrona.

## Algoritmo realmente implementado

Não é inferência pelo nome do projeto: `motor.gerar_horario` chama explicitamente `executar_algoritmo_genetico` e, quando o custo é positivo, `executar_simulated_annealing`. Não há backtracking, solver CSP, MILP ou enumeração exaustiva. O problema é de satisfação/otimização de restrições, resolvido por heurística híbrida.

1. Coordenação define professor, disciplina, turma e quantidade de aulas. Professor declara slots disponíveis. A interface envia IDs do período e solicitante; o serviço lê o banco. Uma rota compatível também aceita coleções completas no payload.
2. Dataclasses imutáveis representam Slot, Professor, Disciplina, Turma e Alocacao. Não existe representação de sala. Cada alocação é expandida em `carga_horaria` objetos Aula, onde a carga significa períodos semanais, não horas de 60 minutos.
3. Slot combina dia (segunda a sábado), turno, início em minutos e duração. O domínio de cada aula é a interseção dos slots disponíveis do professor com o turno da turma.
4. Cromossomo é lista de índices de slots, um por aula. População de 40: 28 indivíduos gulosos aleatorizados evitam ocupações imediatas; 12 são aleatórios. Se o guloso não encontra vaga livre, aceita conflito temporário.
5. AG: torneio de 3, crossover uniforme com probabilidade 0,85, mutação por indivíduo com probabilidade 0,25, elitismo de 3, até 60 gerações. Mutação prioriza aulas em conflito com probabilidade 0,8.
6. Restrições obrigatórias avaliadas: professor simultâneo, turma simultânea e slot fora do domínio permitido. Cada ocorrência além da primeira em uma ocupação soma uma violação. Disponibilidade/turno são também preservados pelos operadores.
7. Validação prévia rejeita falta de slots/alocações, referências inexistentes, cargas não positivas, sobreposição de horários e excesso de carga por professor, por professor/turno ou por turma. São condições necessárias; não demonstram viabilidade global.
8. Restrições desejáveis: reduzir slots vazios entre primeira e última aula, por professor e por turma, separadamente em cada dia/turno. Intervalos em minutos entre slots não contam como janela. Preferência de disciplina existe no banco, mas não é utilizada no motor.
9. Função a minimizar: `C = 10000 × (conflitos_professor + conflitos_turma + fora_disponibilidade) + 10 × janelas_professor + 10 × janelas_turma`. Não há fitness inverso separado. Custo menor vence torneios e seleção do melhor.
10. SA inicia na melhor solução do AG, temperatura 400, final 0,5, resfriamento 0,985 e 12 tentativas por temperatura. Move uma aula ou troca slots entre duas (probabilidade de troca 0,35). Aceita melhora/empate e piora com probabilidade `exp(-delta/T)`. Guarda a melhor solução visitada. AG/SA param antecipadamente com custo zero; caso contrário, pelos limites de gerações/temperatura.

O serviço aceita apenas resultado com zero violações fortes, grava aulas e métricas e retorna 201; falha gera diagnóstico e 422. Custo não zero pode representar grade válida com janelas. Não há garantia de ótimo global nem prova de impossibilidade quando a busca termina com conflitos. O peso finito de 10000 não é uma otimização lexicográfica; em instâncias extremas a escala de janelas poderia superar sua prioridade. Na escala de teste não foi demonstrado esse problema.

## Problemas identificados na leitura

| Problema | Evidência/efeito |
|---|---|
| Autenticação apenas visual | Login verifica senha mas não estabelece sessão; API sem permissões e estado público expõem dados e permitem escrita anônima. |
| Nome descartado | Formulários pedem nome; modelo Usuario não o armazena. |
| Duração ignorada | `salvar_slot` reutiliza PeriodoAula por início/turno sem atualizar duração. |
| Sábado oculto | Schedule e Availability usam `weekDays.slice(0, 5)`. |
| Histórico destruído | Remoção de slot/alocação apaga AulaAgendada explicitamente. |
| Preferência de horário inoperante | Formulário oferece slotId, mas salvar_alocacao não o persiste nem o motor o considera. Payload legado chega a inventar disponibilidade a partir dele. |
| Validações incompletas | PATCH de PeriodoAula valida instância sem os campos antigos; ValidationError Django não é convertido consistentemente em resposta REST. |
| Recuperação de senha incompleta | Botão apenas orienta procurar administrador; não há fluxo de redefinição na tela. |
| Estrutura acadêmica parcial na UI | Curso/quantidade de alunos não são editáveis adequadamente; matriz curricular e período têm API, mas não telas completas. |
| Disponibilidade concorrente | Cliques sucessivos podem enviar substituições baseadas em estado antigo. |
| Documentação desatualizada | SPEC mistura armazenamento local antigo com integração atual ao banco. |
| Configuração de desenvolvimento | SECRET_KEY fixo, DEBUG ativo e hosts/CORS irrestritos. |

Exportação existente: CSV separado por ponto e vírgula, com BOM UTF-8, legível em planilhas; não existe arquivo XLSX nativo nem agrupamento avançado. Salas não existem e estão fora do escopo obrigatório nos PDFs. Não serão apresentadas como recurso implementado ou testado.

## Plano de evolução

Identidade escolhida: **Orbe Acadêmico**. Preservar framework, rotas, tabelas existentes e algoritmo; corrigir autenticação, integridade e inconsistências de formulário; redesenhar componentes com tipografia legível e tema acadêmico; ampliar testes de fluxos reais e documentar limitações. O SPEC original é mantido como registro histórico, não como instrução vigente. Nenhum commit ou publicação remota está autorizado.

## Referência inicial

Antes de modificar o código, os seis testes independentes do motor passaram em Python 3.14.2 (8,248 s), incluindo 23 aulas e escala de 50 professores/14 turmas/252 aulas. Instalação das dependências completas e demais verificações são registradas no relatório final.
