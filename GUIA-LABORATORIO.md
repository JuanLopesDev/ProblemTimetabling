# Rodar o Orbe Acadêmico no laboratório

## O que precisa estar instalado

Você confirmou que o laboratório já tem **Python 3.12 ou superior** e **Node.js com npm**. Também precisa de um navegador atual (Chrome ou Edge) e acesso à internet **na primeira instalação**, quando Python e npm baixam as bibliotecas. O programa usa as portas locais **8000** e **5173**.

## Primeira vez

1. Copie o arquivo `Orbe-Academico-Laboratorio.zip` para o computador do laboratório e extraia a pasta inteira em um local onde você possa gravar arquivos, como Documentos. Não execute dentro do ZIP.
2. Abra a pasta `orbe-academico` extraída e dê duplo clique em **INICIAR.cmd**.
3. Aguarde a instalação inicial. O script cria `.venv`, instala as dependências do backend e do frontend, prepara `db.sqlite3`, inicia os servidores e abre `http://127.0.0.1:5173/`.
4. Na página de primeiro acesso, crie o administrador com seu e-mail e uma senha de pelo menos seis caracteres.

Se o Windows mostrar uma pergunta de segurança para executar o arquivo `.cmd`, confirme apenas se ele veio da sua cópia deste projeto. Se aparecer erro de instalação, verifique a internet e execute **INICIAR.cmd** outra vez. O script não apaga o banco.

## Toda vez que for usar

Dê duplo clique em **INICIAR.cmd**. Use a página que abre no navegador. Para encerrar os servidores, dê duplo clique em **PARAR.cmd**. Fechar a aba do navegador sozinho não para os servidores.

Os dados ficam em `db.sqlite3` dentro da pasta. Para continuar em outra máquina, copie também esse arquivo com os servidores parados. Não use `seed_teste.py --reset` em uma base que queira preservar.

## Se quiser mostrar dados fictícios

Em um banco **vazio**, abra PowerShell na pasta do projeto e execute:

```powershell
.\.venv\Scripts\python.exe seed_teste.py 42
```

Depois use `admin@orbe.example` ou `coordenacao@orbe.example` com senha `123456`. O seed verifica se o banco já contém dados e recusa sobrescrevê-los. Se você já criou o administrador, use os seus próprios cadastros; não precisa do seed.

## Problemas comuns

| Mensagem/sintoma | Ação |
|---|---|
| Python ou npm não encontrado | Confira se os comandos `python --version` e `npm --version` funcionam em um PowerShell novo. |
| Porta 8000 ou 5173 em uso | Execute `PARAR.cmd` se foi o Orbe que ficou aberto; caso contrário, encerre a aplicação que usa a porta. |
| Erro ao baixar bibliotecas | Confirme internet e acesso aos registros Python/npm do laboratório. A primeira instalação precisa de ambos. |
| Página abre, mas diz servidor indisponível | Aguarde alguns segundos, atualize a página e consulte `.runtime/backend-error.log`. |
| Esqueceu a senha de professor/coordenador | O administrador pode redefini-la em **Usuários → Editar acesso**. |

O sistema foi testado localmente em Windows com Python 3.14.2, Node.js 24.14.1 e Chrome. A interface e a API responderam HTTP 200 após o uso de **INICIAR.cmd**. A implantação em uma rede pública não faz parte deste modo de laboratório.
