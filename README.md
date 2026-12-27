# TaskFlow

Sistema full-stack para gestão ágil de tarefas e espaços de trabalho em quadro Kanban, desenvolvido com **Python / Django 5.2** no back-end e **HTML5, CSS3 (Design System próprio + Bootstrap 5.2), JavaScript ES6+, Chart.js 4 e SweetAlert2** no front-end.

---

## ✨ Funcionalidades

- **Autenticação completa**: cadastro com validação de senha em tempo real, login, logout seguro via `POST` e alteração de senha.
- **Dashboard analítico**:
  - Cards de KPI com contagem agregada por status (*À fazer*, *Em andamento*, *Pausadas* e *Concluídas*).
  - Barra de **Taxa de Conclusão Geral**.
  - Gráficos interativos com Chart.js v4 (tarefas ativas por prioridade e distribuição por espaço de trabalho).
- **Espaços de Trabalho (Workspaces)**: criação, edição, exclusão lógica (*soft delete*) e busca instantânea.
- **Quadro Kanban Interativo**:
  - **Drag & Drop** entre colunas com atualização otimista e persistência automática via `fetch` + CSRF.
  - Filtro em tempo real por **texto** (título/descrição) e **prioridade** (*Baixa*, *Média*, *Alta*, *Urgente*).
  - Modais para criação, edição, alteração rápida de status e visualização completa de detalhes da tarefa.
- **Perfil do Usuário**:
  - Edição de dados pessoais, alteração de senha com controle de visibilidade e gestão de endereço com **busca automática por CEP** e máscaras de CEP/telefone.
- **Segurança e Auditoria**:
  - Isolamento por usuário em todas as rotas e operações (proteção contra IDOR).
  - Logs de auditoria com `django-easy-audit` e painel administrativo personalizado com `django-jazzmin`.
  - Suíte de testes automatizados (`manage.py test`).

---

## 🛠️ Pré-requisitos

- [Docker](https://www.docker.com/) e Docker Compose (ou Python 3.12+ para execução local)

---

## 📥 Clone

```bash
git clone https://github.com/lucas-ioliveira/task_flow.git
cd task_flow
```

---

## ⚙️ Variáveis de Ambiente

Crie um arquivo `.env` na raiz do projeto com:

```env
SECRET_KEY=sua-chave-secreta-aqui
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
```

---

## 🚀 Primeiros passos (Docker)

No diretório do projeto, execute:

```bash
docker compose -f docker-compose.yml up -d --build
```

Verifique se o container está em execução:

```bash
docker ps -a
```

Para criar um superusuário e acessar o painel administrativo (`/admin`):

```bash
docker exec -it task_flow_app python manage.py createsuperuser
```

### Rodando os testes automatizados

```bash
python manage.py test
```

---

## 📸 Telas do Sistema

> Todas as telas internas exigem autenticação; apenas **Login** e **Cadastro** são de acesso público.

### Login

![Login](shared/static/assets/img/docs/login.png)

### Cadastro

![Cadastro](shared/static/assets/img/docs/cadastro.png)

### Dashboard

Ao realizar o login, o usuário visualiza seus KPIs, taxa de conclusão geral e gráficos por prioridade e espaço de trabalho.

![Dashboard](shared/static/assets/img/docs/dashboard.png)

### Espaços de Trabalho

Listagem de espaços com busca instantânea, criação, edição e acesso direto ao quadro Kanban.

![Espaços de Trabalho](shared/static/assets/img/docs/workspace.png)

### Quadro Kanban (Tarefas)

Visualização das tarefas por coluna com suporte a **Drag & Drop**, filtro por texto e filtro por prioridade.

![Kanban](shared/static/assets/img/docs/kanban.png)

**Adicionar tarefa**

![Nova Tarefa](shared/static/assets/img/docs/nova-tarefa.png)

**Detalhes da tarefa**

![Detalhes da Tarefa](shared/static/assets/img/docs/detalhes-tarefa.png)

### Perfil

Visualização e edição de dados pessoais, senha e endereço com preenchimento automático via CEP.

![Perfil](shared/static/assets/img/docs/perfil.png)

### Administração do sistema

Painel administrativo estilizado com Jazzmin e auditoria via Easy Audit.

![Admin](shared/static/assets/img/docs/admin.png)
