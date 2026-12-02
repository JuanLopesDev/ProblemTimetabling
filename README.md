# Orbe Acadêmico

Sistema web de planejamento acadêmico e geração automática de horários. A coordenação define **quem ensina qual disciplina para qual turma**; o motor decide **quando cada aula acontece**, respeitando disponibilidade docente e turno e buscando reduzir períodos vagos.

Versão acadêmica personalizada para Juan Lopes Silvério a partir da base Timetabling fornecida. A autoria da base e a evolução estão distinguidas em [ORIGEM.md](ORIGEM.md). O código desta versão está publicado em [ProblemTimetabling](https://github.com/JuanLopesDev/ProblemTimetabling).

![Painel do Orbe Acadêmico](docs/imagens/dashboard.png)

**Para usar no laboratório:** copie o ZIP de entrega e siga [GUIA-LABORATORIO.md](GUIA-LABORATORIO.md). O iniciador `INICIAR.cmd` instala o necessário na primeira execução e abre a aplicação.

## Tecnologias

| Camada | Versões efetivamente instaladas e verificadas |
|---|---|
| Backend | Python 3.14.2; Django 6.1.3; Django REST Framework 3.18.3 |
| Dependências Python | asgiref 3.13.0; sqlparse 0.6.1; tzdata 2026.6 |
| Frontend | React/React DOM 19.3.1; TypeScript 7.0.2 |
| Ferramentas e ícones | Node.js 24.14.1; npm 11.11.0; Vite 6.4.6; plugin React 5.2.0; Lucide 0.468.0 |
| Banco | SQLite, pelo driver distribuído com Python; ORM e migrações Django |

Django exige Python >= 3.12. A combinação acima foi testada no Windows. Os frameworks e as versões resolvidas do projeto original foram preservados; o manifesto npm agora fixa as mesmas versões do lockfile.

## Instalação e execução

Abra um terminal na pasta deste README, sem misturar com o projeto da pasta superior.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Em outro terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Abra o endereço mostrado pelo Vite, normalmente `http://localhost:5173`. A interface repassa `/api` para o backend na porta 8000. Se o Vite escolher outra porta, inclua a origem em `DJANGO_CSRF_TRUSTED_ORIGINS` antes de iniciar o backend. Não abra `index.html` diretamente.

No primeiro acesso, crie o administrador. Ele cadastra coordenadores e professores em **Usuários**. O nome é persistido; contas antigas sem nome continuam exibindo o nome derivado do e-mail. Senhas podem ser redefinidas pelo administrador em **Editar acesso**; recuperação automática por e-mail não está implementada.

### Banco e configuração

`manage.py migrate` cria `db.sqlite3` na raiz. Não execute `docs/queries.sql` sobre esse banco: ele é uma referência histórica; as migrações são a fonte da estrutura executável. A migração `0002_usuario_nome` adiciona uma coluna opcional sem remover ou renumerar registros.

O banco usa chaves estrangeiras, unicidades, restrições CHECK e transações. As conexões SQLite ativam WAL; gravações relacionadas são atômicas. Faça backup de bases reais antes de atualizar. Os testes Django usam banco separado em memória.

Variáveis de ambiente disponíveis (exemplo de nomes em `.env.example`; o arquivo não é carregado automaticamente):

| Variável | Uso |
|---|---|
| `ORBE_DB_PATH` | Caminho de banco alternativo, útil para demonstração e testes |
| `DJANGO_SECRET_KEY` | Segredo da aplicação; o padrão serve apenas para desenvolvimento local |
| `DJANGO_DEBUG` | `1` em desenvolvimento; `0` exige implantação configurada com HTTPS |
| `DJANGO_ALLOWED_HOSTS` | Hosts separados por vírgula |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Origens completas autorizadas, separadas por vírgula |

Em PowerShell: `$env:ORBE_DB_PATH = 'C:\caminho\orbe-demo.sqlite3'`. A pasta de destino deve existir. Ao usar `DJANGO_DEBUG=0`, os cookies exigem HTTPS. Esta entrega fornece execução e build locais, não uma implantação pública configurada.

### Demonstração opcional

Em banco **vazio**, `python seed_teste.py 42` cria 10 professores, 3 turmas, 12 disciplinas e tenta gerar a grade. Contas fictícias: `admin@orbe.example`, `coordenacao@orbe.example` e `ana.silva@orbe.example`; senha de demonstração `123456`. O script recusa bancos já preenchidos. A opção explícita `--reset` apaga o banco configurado e existe apenas para recriar demonstrações descartáveis.

O cenário do seed usa disponibilidade aleatória e não garante sucesso para toda semente. Para um exemplo pequeno, reprodutível e sem escrita no banco, execute `python -m scripts.verificar_motor`.

## Funcionalidades

- Primeiro administrador único, login, logout, sessão no servidor, autorização por perfil e proteção CSRF.
- Administração de usuários: criação, edição de nome/e-mail, redefinição de senha e exclusão quando não há vínculos impeditivos.
- Cursos, turmas, disciplinas e alocações manuais com carga em aulas semanais.
- Horários-base por dia, início, duração e turno; verificação de sobreposição e valores inválidos.
- Disponibilidade do professor em slots existentes, inclusive sábado; coordenação consulta os horários declarados.
- Geração síncrona, diagnóstico de falha, métricas e persistência de aulas e execuções.
- Grade por turno e turma; docente recebe somente suas aulas pelo adaptador da interface.
- Exportação CSV UTF-8, separada por ponto e vírgula e compatível com planilhas. Não é um arquivo XLSX nativo. Células potencialmente interpretadas como fórmulas são escapadas.
- REST para matriz curricular, vínculos professor/disciplina, períodos letivos e preferências. Esses recursos não têm telas completas próprias.

Slots e alocações usados em uma grade não podem ser excluídos pela interface, preservando o histórico. A duração de um período de aula é compartilhada entre os dias que usam o mesmo início e turno; a tela informa essa regra. A interface trabalha com o período ativo mais recente; a API permite indicar outro período na geração.

## Arquitetura

```mermaid
flowchart LR
    UI[React: telas e formulários] -->|fetch JSON + cookie + CSRF| API[Django REST Framework]
    API --> AD[ui.py: adaptador de registros]
    API --> SV[services.py: geração e persistência]
    AD --> DB[(SQLite / ORM)]
    DB --> SV
    SV --> V[Validação / domínio]
    V --> AG[Algoritmo genético]
    AG --> SA[Simulated Annealing quando custo > 0]
    SA --> R[Resultado validado]
    R --> SV
    SV --> DB
```

`App.tsx` coordena navegação e estado, sem biblioteca de roteamento. `shared/api.ts` centraliza HTTP e conversões; `brand.ts` centraliza identidade; `export.ts` cuida do formato CSV. O estado acadêmico vem do banco. O navegador guarda o cookie de sessão HttpOnly; dados de localStorage não autorizam acesso.

`access.py` reúne autenticação, permissões e conversão de erros REST. `ui.py` traduz os formulários para entidades. `views.py` e `serializers.py` expõem o roteador REST. `services.py` converte os dados para o domínio independente do ORM e salva resultados. O pacote `core` não foi alterado: seus sete arquivos têm os mesmos hashes da base recebida.

```text
orbe-academico/
├── config/                  # configurações, URLs e WSGI
├── frontend/
│   ├── src/App.tsx          # composição das telas e estado
│   ├── src/components/      # auth, layout, modals, shared, ui, views
│   ├── src/styles.css       # tokens e componentes visuais
│   └── package-lock.json    # versões reproduzíveis
├── timetabling_api/
│   ├── core/                # domínio, validação, custo, AG e SA
│   ├── benchmarks/          # instâncias sintéticas originais
│   ├── migrations/          # evolução do banco
│   ├── tests/               # motor, banco, API, sessão e fluxos
│   ├── models.py / serializers.py / views.py
│   ├── access.py / ui.py / services.py
├── scripts/                 # auditoria do motor e teste de navegador
├── docs/                    # diagnóstico, algoritmo, relatório e origem técnica
├── seed_teste.py            # demonstração protegida contra limpeza acidental
└── requirements.txt
```

### Endpoints e compatibilidade

As rotas e os campos já usados pela interface foram preservados, com campos adicionais de nome e sessão. **O acesso anônimo de antes foi corrigido:** clientes precisam autenticar e enviar cookie/CSRF para operações de escrita.

- `GET /api/ui/estado/`: estado e usuário atual; anônimo recebe somente estrutura vazia e indicação de primeiro acesso.
- `POST /api/ui/login/`, `POST /api/ui/logout/`.
- `POST /api/ui/contas/`; `PUT/DELETE /api/ui/contas/<id>/`.
- `POST /api/ui/registros/<section>/`; `PUT/DELETE /api/ui/registros/<section>/<id>/`, com `slots`, `academic`, `allocations` ou `availability`.
- `PUT /api/ui/disponibilidade/`: o professor substitui exclusivamente sua disponibilidade.
- `POST /api/execucoes/gerar/`: período letivo e semente opcional; o solicitante autenticado prevalece sobre IDs enviados.
- Roteador REST em `/api/`: usuarios, professores, disciplinas, professores-disciplinas, periodos-letivos, cursos, cursos-disciplinas, turmas, periodos-aula, slots, disponibilidades, alocacoes, preferencias-disciplinas. Execucoes, aulas-agendadas e diagnosticos têm leitura, além da ação específica de geração.

## Algoritmo e regras

A implementação é **AG + SA, com inicialização parcialmente gulosa**, comprovada pelas chamadas em `core/motor.py`. Não utiliza backtracking nem solver CSP/MILP. Professor, disciplina e turma permanecem fixos; o algoritmo otimiza somente o slot das aulas.

Cada alocação de `n` aulas é expandida em `n` genes. Um gene armazena o índice de um slot permitido: disponibilidade do professor ∩ turno da turma. O AG cria 40 indivíduos (70% gulosos aleatorizados e 30% aleatórios), usa torneio de 3, crossover uniforme (0,85), mutação (0,25), elitismo de 3 e até 60 gerações. Conflitos podem aparecer na busca, mas não são aceitos na grade final.

O SA refina o melhor cromossomo quando o custo não é zero. Temperatura inicial 400, final 0,5, multiplicador 0,985 e 12 tentativas por temperatura. Move uma aula ou troca dois slots compatíveis. Pioras podem ser aceitas por `exp(-delta/T)`; a melhor solução visitada é preservada.

**Obrigatórias:** não repetir professor ou turma no mesmo slot; respeitar disponibilidade e turno; cumprir exatamente o número de aulas das alocações. Antes da busca, rejeitam-se horários sobrepostos, referências ausentes, cargas não positivas e insuficiências conhecidas de capacidade.

**Desejáveis:** reduzir janelas de professores e turmas dentro de cada dia/turno. Uma janela é um slot vazio entre o primeiro e o último ocupados; um intervalo físico entre slots não conta automaticamente como janela. Preferência ordinal de disciplinas não participa do motor.

```text
custo = 10000 × (conflitos_professor + conflitos_turma + fora_disponibilidade)
      +    10 × janelas_professor
      +    10 × janelas_turma
```

Não há uma função de fitness inversa adicional: compara-se diretamente o custo. O AG para com custo zero ou limite de gerações; SA para com custo zero ou temperatura final. O serviço retorna 201 e persiste a grade somente com zero violações obrigatórias. Uma busca que termina com conflitos retorna 422 e diagnóstico; isso não constitui prova matemática de impossibilidade.

Detalhamento das dez etapas, parâmetros e exemplo executado: [ALGORITMO.md](docs/ALGORITMO.md).

## Exemplo de uso

1. Administrador cadastra a equipe. Coordenação cadastra curso, turma, disciplinas e horários-base.
2. Cada professor entra e marca os horários em **Disponibilidade**.
3. Coordenação cria **Alocações** indicando docente, disciplina, turma e aulas semanais.
4. Aciona **Gerar grade de horários** e verifica o resultado ou o diagnóstico.
5. Consulta **Horários**, seleciona turno/turma e baixa o CSV. O professor consulta sua própria grade.

Exemplo pequeno executado, semente 42: Ana leciona duas aulas de Matemática e Bruno uma de História para a mesma turma; todos disponíveis em três slots de segunda. Resultado: História às 08:00, Matemática às 08:50 e 09:40. Zero conflitos, zero janelas e carga completa. A ordem é resultado da semente, não uma regra fixa de prioridade por disciplina.

## Testes e verificação

```powershell
.\.venv\Scripts\python.exe manage.py test -v 2
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m scripts.verificar_motor
cd frontend
npm run build
```

`scripts/browser-smoke.cjs` executa um fluxo completo com Playwright e Chrome headless, baixando e conferindo o CSV e capturando desktop/celular. Exige o pacote Playwright acessível ao Node e **uma base vazia isolada**, backend e Vite já iniciados; cria dados fictícios. Na execução desta entrega foi usado o Playwright do runtime Codex, sem adicioná-lo às dependências da aplicação. O script não limpa dados automaticamente.

Resultados e limites da validação: [RELATORIO_FINAL.md](docs/RELATORIO_FINAL.md). A análise inicial está em [DIAGNOSTICO.md](docs/DIAGNOSTICO.md).

## Limites e próximos passos

- Salas não são modeladas; sua gestão/alocação não integra a implementação recebida.
- Recuperação automática por e-mail, XLSX nativo e exportações agrupadas avançadas não estão implementados. Há redefinição administrativa e CSV.
- Matriz curricular, preferências e períodos têm recursos REST; faltam telas completas, seleção de execuções históricas e publicação de versões.
- O frontend mostra a execução mais recente, inclusive uma falha; o histórico anterior permanece consultável pela API autorizada.
- A geração é síncrona e mantém transação durante a busca; concorrência elevada e implantação distribuída exigem evolução específica.
- Os cenários sintéticos não substituem validação com dados reais da instituição. O motor não garante ótimo global nem sucesso em toda instância viável.
- Implantação pública, e-mail, rate limiting de login, política institucional de senhas e auditoria de produção não foram configurados nesta entrega.

## Novo repositório

O pacote de entrega contém código, testes e documentação, sem banco, dependências instaladas ou histórico Git do projeto superior. Copie a pasta para o local do novo repositório e confira `ORIGEM.md`. `.gitignore` exclui bancos, segredos locais e artefatos. A publicação foi feita no repositório ProblemTimetabling, preservando o histórico Git existente.
