# Orbe Acadêmica — Timetabling

Aplicação independente para planejamento acadêmico e geração de horários. O backend é uma API REST em **C#/.NET 10**, EF Core e SQL Server; o frontend usa **React, TypeScript e Vite**.

## Estrutura

```
new-timetabling/
├── backend/AcademicTimetabling.Domain/        # Entidades e regras centrais
├── backend/AcademicTimetabling.Application/   # Contratos, DTOs e abstrações
├── backend/AcademicTimetabling.Infrastructure/# EF Core, SQL Server e serviços
├── backend/AcademicTimetabling.Api/           # Controllers MVC, autenticação e HTTP
├── frontend/                         # SPA React
└── AcademicTimetabling.slnx
```

## Pré-requisitos

- .NET SDK 10;
- SQL Server acessível localmente ou em ambiente autorizado;
- Node.js 24+ e npm;
- Visual Studio 2026 (opcional para abrir a solução).

## Configuração segura

Não grave senhas, connection strings com credenciais ou a chave JWT no repositório. Configure variáveis de ambiente antes de iniciar a API:

```powershell
$env:ConnectionStrings__Timetabling = 'Server=SEU_SERVIDOR;Database=AcademicTimetabling;Trusted_Connection=True;TrustServerCertificate=True;'
$env:Jwt__Secret = 'gere-uma-chave-aleatoria-com-pelo-menos-32-caracteres'
$env:BootstrapAdmin__Email = 'admin@exemplo.edu.br'
$env:BootstrapAdmin__Password = 'defina-uma-senha-forte'
```

Para autenticar o frontend, o administrador inicial deve ser criado uma única vez após a migration:

```powershell
dotnet run --project backend/AcademicTimetabling.Api -- --seed-admin
```

O comando falha se e-mail ou senha não forem configurados, e não sobrescreve um usuário existente.

## Banco de dados e migrations

O projeto está configurado para SQL Server e já contém a migration inicial em `Migrations/20261110210000_InitialCreate.cs`. Instale a ferramenta EF Core em sua máquina, se necessário, e aplique-a somente na base SQL Server autorizada para o ambiente local ou de homologação:

```powershell
dotnet tool install --global dotnet-ef --version 10.0.10
dotnet ef database update --project backend/AcademicTimetabling.Api
```

Para mudanças futuras no modelo, crie uma nova migration antes de aplicar: `dotnet ef migrations add NomeDaMudanca --project backend/AcademicTimetabling.Api`. Não execute esses comandos contra produção. A API inclui índices, chaves estrangeiras, checagens de valores positivos e regras de conflito de professor/turma para intervalos sobrepostos.

## Execução

Em dois terminais, dentro de `new-timetabling`:

```powershell
dotnet run --project backend/AcademicTimetabling.Api
```

```powershell
Copy-Item frontend/.env.example frontend/.env.local
Set-Location frontend
npm ci
npm run dev
```

O backend usa a porta informada pelo perfil de execução. Ajuste `VITE_API_URL` conforme a URL efetiva da API, incluindo `/api`.

## Endpoints principais

- `POST /api/auth/login`
- `GET /api/dashboard`
- `/api/courses`, `/api/professors`, `/api/subjects`
- `/api/time-slots`, `/api/class-groups`, `/api/schedule-entries`

Todos os endpoints, exceto login, exigem JWT Bearer. Recursos de catálogo e alocações suportam listagem, consulta por ID, criação, edição e exclusão.

## Arquitetura e convenções

A solução adota uma separação de responsabilidades inspirada em Clean Architecture:

`Domain → Application ← Infrastructure ← API`

- **Domain:** entidades sem dependência de HTTP, EF Core ou UI.
- **Application:** DTOs, contratos e exceções de regra de negócio.
- **Infrastructure:** persistência SQL Server, EF Core e implementações de serviços.
- **API:** Controllers MVC, autenticação JWT, CORS, composição de dependências e respostas HTTP.

Os Controllers recebem requisições e delegam regras de alocação ao serviço apropriado; regras de conflito não ficam na interface. Nenhuma migration é aplicada automaticamente pelo projeto.

## Validação de horários

Ao criar ou editar uma alocação, a API impede sobreposição de intervalos no mesmo dia para a mesma turma ou para o mesmo professor. A regra considera qualquer sobreposição parcial, não somente faixas idênticas.
