# Relatório de entrega — Orbe Acadêmico

Data: 02/12/2026. Desenvolvimento local seguido de publicação autorizada em `JuanLopesDev/ProblemTimetabling`, com o histórico remoto preservado. O projeto Adapta da pasta superior e o ZIP original em Downloads foram preservados. A implementação foi extraída e trabalhada em `orbe-academico/`, mantendo a estrutura da base.

## 1. Nome e identidade

**Orbe Acadêmico — Planejamento acadêmico.** Nome adotado para esta versão; não representa verificação de exclusividade comercial de marca. Identidade centralizada em `frontend/src/components/shared/brand.ts`, aplicada ao acesso, sidebar, cabeçalho, rodapé, título HTML, pacote npm e documentação. O rodapé identifica Juan Lopes Silvério; `ORIGEM.md` distingue autoria da base e evolução acadêmica.

## 2. Tecnologias e arquitetura identificadas

Frontend React 19.3.1, React DOM 19.3.1, TypeScript 7.0.2, Vite 6.4.6, plugin React 5.2.0 e Lucide 0.468.0. Backend Python, Django 6.1.3, DRF 3.18.3 e SQLite. Execução validada com Python 3.14.2, Node 24.14.1 e npm 11.11.0 no Windows.

SPA com estado coordenado por App, componentes por responsabilidade, cliente fetch, API JSON, adaptador UI, recursos REST, serviços de geração, ORM e domínio matemático independente. Migrações e transações preservam relações, com unicidades e chaves estrangeiras. Detalhes e mapa dos endpoints: README e DIAGNOSTICO.

## 3. Heurística encontrada

Híbrido **algoritmo genético + Simulated Annealing**, com inicialização gulosa aleatorizada de 70% da população. A identificação foi feita pela leitura das chamadas e operadores implementados, não pelo nome de arquivos ou pelos requisitos.

Os **sete arquivos do pacote core permanecem byte a byte iguais** aos originais, comprovados por SHA-256. Não foi trocado o algoritmo, objetivo, parâmetros padrão ou framework. O script de auditoria adicional não faz parte da lógica de geração.

## 4. Funcionamento da geração

Alocações e disponibilidade vêm do banco no fluxo principal. Cada carga semanal é expandida em aulas, e cada aula vira um gene com um índice de slot. O domínio permitido respeita disponibilidade e turno. AG seleciona por torneio, faz crossover uniforme, mutação e elitismo. SA move/troca aulas, aceita melhorias e eventualmente pioras por temperatura e preserva o melhor resultado.

O custo é `10000 × violações obrigatórias + 10 × janelas docentes + 10 × janelas de turmas`. O serviço só aceita resultado sem violações obrigatórias. O processo encerra com custo zero ou os limites de gerações/temperatura. A busca não garante ótimo nem prova inviabilidade quando falha. A explicação completa das dez etapas e um exemplo executado estão em **ALGORITMO.md**.

## 5. Alterações visuais

- Sidebar em azul profundo com destaque verde, perfil identificado e navegação acessível.
- Tela de acesso em duas áreas no desktop, composição gráfica em CSS, texto acadêmico e formulário com perfis; adaptação para celular.
- Dashboard com indicadores, acesso rápido, estado da geração e próximos passos.
- Sistema de cores, bordas, espaços e tipografia organizado em CSS legível, substituindo regras minificadas e sobrescritas acumuladas.
- Formulários, tabelas, botões, mensagens, estados vazios e modais consistentes; foco visível, diálogo identificado, Escape e contenção de foco.
- Grade/disponibilidade mostram os dias cadastrados, incluindo sábado. Tabelas e grades rolam dentro de seus painéis em telas pequenas.
- Textos de alocação corrigidos para indicar escolha de professor/disciplina/turma/carga, sem prometer escolha manual de horário.

Imagens finais: `imagens/login.png`, `imagens/dashboard.png` e `imagens/grade-mobile.png`.

## 6. Melhorias no código

- `access.py` centraliza autenticação por sessão, regras de autorização e respostas de erro REST.
- Sessão verificada no servidor, cookies HttpOnly e CSRF; o localStorage deixou de ser uma fonte de identidade. Removido somente o hook legado sem chamadas, confirmado por busca.
- Nome de usuário persistido por migração aditiva, com fallback para contas antigas. Edição de conta e redefinição administrativa de senha integradas à UI.
- Identidade em `brand.ts` e exportação em `export.ts`; CSV escapa aspas, separadores e texto interpretável como fórmula.
- Colunas das tabelas definidas uma vez, compartilhando rótulos/chaves, sem repetir seleção de campos para cada célula.
- Dependências npm fixadas nas versões já resolvidas pelo lockfile original.
- Configuração por ambiente para banco, segredo, hosts, DEBUG e origens; CORS irrestrito retirado do fluxo porque frontend/API usam o proxy de mesma origem.
- Script de seed recusa base preenchida por padrão; recriação destrutiva exige `--reset` explícito.
- Rotas e formato principal de dados preservados. A autenticação passou a ser obrigatória: clientes legados precisam enviar sessão e CSRF. Essa é uma alteração intencional de segurança, documentada.

## 7. Funcionalidades verificadas

| Área | Verificação executada |
|---|---|
| Primeiro acesso e usuários | Administrador único; criação de professor/coordenador; nome persistido; edição; redefinição de senha; exclusão sem vínculos |
| Login e permissões | Sessão, logout, bloqueio anônimo, CSRF, bloqueio de escrita docente em cadastros/geração e bloqueio de alteração da disponibilidade alheia |
| Estrutura acadêmica | Cadastro/consulta/edição/exclusão de cursos, turmas e disciplinas; quantidade de alunos |
| Slots | Cadastro, edição de início/duração, exclusão sem histórico, sobreposição entre turnos e PATCH inválido |
| Disponibilidade | Marcar slots/turno, recarregar e ler persistência; substituição; rollback quando um slot é inválido; sábado |
| Alocações | Cadastro/consulta/edição/exclusão sem histórico, carga semanal e vínculos |
| Geração | Via IDs, payload legado e demonstração; êxito, falha com diagnóstico e persistência de aulas |
| Grade | Turno/turma, sábado, visão do professor e leitura após nova sessão |
| Exportação | Download real de CSV e conferência de professor, disciplina e sábado; teste de escaping |
| Histórico | Tentativas de excluir slot/alocação usados são rejeitadas sem apagar aulas anteriores |
| API REST | CRUD dos 13 recursos editáveis e consulta dos três recursos somente leitura; POST genérico rejeitado nesses três |
| Migração | Base na migração original recebeu a coluna de nome preservando registro legado |
| Salas | **Não existe módulo na base; não foi declarado implementado ou testado** |

## 8. Testes e resultados

| Verificação | Resultado observado |
|---|---|
| Referência, antes de alterar código | 13 testes originais passaram; 7,137 s |
| Suíte final Django | **20 testes passaram**; 63,483 s; banco de teste descartável |
| `manage.py check` | Nenhum problema identificado |
| `makemigrations --check --dry-run` | Nenhuma mudança de modelo sem migração |
| Build final TypeScript/Vite | Sucesso; 1.598 módulos; Vite 5,84 s; JS ~278,91 kB e CSS ~19,30 kB antes de gzip |
| Fluxo Playwright/Chrome | Passou do primeiro cadastro à geração/exportação, com login dos três perfis; nenhuma exceção JavaScript |
| Responsividade | 1440×1000 e 390×844; menu móvel e navegação reais; sem transbordamento horizontal da página; grade com rolagem interna |
| Verificação após refatorar tabela/modal | Edição abriu, Escape fechou, tabela manteve registro e navegação móvel funcionou |
| CSV | Download validado e teste de fórmulas/aspas/separadores passou |
| Migração 0001 → 0002 | Registro anterior mantido; nome novo inicialmente vazio |
| Seed, banco vazio, semente 42 | 10 professores, 3 turmas, 12 disciplinas, 25 slots, 36 alocações, 182 disponibilidades; **72 aulas geradas, CONCLUIDA** |
| Seed, banco preenchido | Recusou com código 2; contagens de usuários/alocações/aulas permaneceram 3/1/2 |
| Integridade do core | Sete arquivos com hashes idênticos ao ZIP original |

Auditoria independente do motor: verifica a quantidade exata de aulas por alocação, referências professor/disciplina/turma, disponibilidade, turno e ausência de pares professor/slot e turma/slot repetidos.

| Cenário | Aulas | Conflitos obrigatórios | Janelas professor / turma | Custo | Tempo observado |
|---|---:|---:|---:|---:|---:|
| Exemplo pequeno, semente 42 | 3 | 0 | 0 / 0 | 0 | 0,0024 s |
| Referência, semente 42 | 252 | 0 | 22 / 4 | 260 | 7,4186 s |
| Referência, semente 123 | 252 | 0 | 24 / 5 | 290 | 6,8621 s |
| Referência, semente 2026 | 252 | 0 | 25 / 2 | 270 | 6,0816 s |

As três execuções de referência usam a mesma instância sintética com 50 professores e 14 turmas e variam a semente da busca. Não são três instituições ou conjuntos de dados reais. Tempos incluem condições locais de execução e não são garantia de desempenho. O exemplo pequeno reproduziu a mesma grade ao repetir a semente.

Evidências estruturadas em `validacao/motor-results.json`, `validacao/browser-results.json` e `validacao/exportacao-validada.csv`. Os scripts de repetição estão em `scripts/`; bases temporárias e dependências não entram no pacote de entrega.

## 9. Problemas encontrados e correções

| Causa encontrada | Correção e evidência |
|---|---|
| API aberta e identidade apenas no navegador | Sessão no servidor, autorização e CSRF; testes de bloqueio e fluxo autenticado |
| Nome digitado descartado | Campo nome, migração, API e UI; teste de criação/edição e migração |
| Duração de slot reutilizado ignorada | Atualização validada do período e mensagem sobre compartilhamento; teste de duração/início |
| PATCH validava período incompleto | Mesclagem de atributos atuais com alterações; teste de patch válido e sobreposição rejeitada |
| Exclusão apagava aulas históricas | Rejeição com mensagem antes da exclusão; contagem de aulas permanece intacta |
| Sábado cortado nas grades | Dias derivados dos slots/aulas; verificação no navegador e na geração |
| Horário preferencial sem efeito | Retirada do campo inoperante; remoção do fallback legado que inventava disponibilidade |
| Disponibilidade sujeita a cliques concorrentes | Controles bloqueados enquanto a gravação está em andamento |
| Curso/alunos não editáveis adequadamente | Campos de curso e quantidade no formulário da turma, persistidos e testados |
| Cadastro inicial ocultava erro do servidor | Mensagem também aparece no modo de configuração |
| Payload legado podia omitir silenciosamente aulas após mapear registros duplicados | Erro transacional em vez de `continue`; não salva uma grade truncada |
| Seed apagava dados imediatamente | Recusa padrão em banco preenchido; teste de preservação |
| Documentação misturava etapas incompatíveis | SPEC marcado histórico; README, diagnóstico e explicação do motor refletem o código atual |

Durante a validação, houve bloqueio inicial do subprocesso esbuild pelo sandbox e falha TLS do npm. O build foi executado com autorização de ambiente e a instalação usou certificados confiáveis do Windows; as versões originais foram mantidas. Os primeiros roteiros de navegador encontraram ambiguidade em rótulos de selects e no contador da navegação; foram acrescentados nomes acessíveis e a bateria completa passou após os ajustes. Essas tentativas interrompidas não foram contadas como êxito.

## 10. Pendências e limites

1. **Salas:** ausentes do modelo e fora do escopo obrigatório dos documentos; não foi inventado um módulo.
2. **Recuperação de senha:** redefinição administrativa funciona; fluxo automático por e-mail permanece pendente.
3. **Exportação:** CSV validado; XLSX nativo e agrupamento avançado por cursos/professores permanecem pendentes.
4. **Telas adicionais:** matriz curricular, preferência ordinal e períodos têm API, mas faltam telas completas; a UI não oferece comparação/seleção de execuções históricas nem publicação de versões.
5. **Preferência de disciplinas:** mantida no banco e na API, sem participação no algoritmo. Não se deve descrevê-la como restrição otimizada.
6. **Histórico:** snapshots da grade e execuções são preservados; entidades cadastrais continuam editáveis em situações permitidas. Não é um sistema completo de versionamento imutável de cadastros. A UI mostra a última execução, mesmo quando falhou.
7. **Escala/concorrência:** geração síncrona dentro de transação e SQLite devem ser avaliados para múltiplos usuários concorrentes. Não houve teste de carga de produção, multi-servidor ou dados reais.
8. **Implantação:** não houve publicação, configuração de HTTPS/reverse proxy, serviço de e-mail, limitação de tentativas de login ou auditoria operacional de produção.
9. **Compatibilidade visual:** inspeção no Chrome desktop e viewport móvel; não foi realizado teste em aparelhos físicos, Safari ou Firefox.
10. **Origem acadêmica:** faltam nome/link/licença do repositório original, não fornecidos no ZIP. Completar atribuição no repositório; não foi criada uma licença presumida.

O projeto está preparado para desenvolvimento e apresentação acadêmica local. Os resultados acima descrevem os testes realizados; não constituem declaração de cobertura de todos os casos possíveis ou de prontidão irrestrita para produção.
