# Doce Lia · sistema (UC3 · Programador Web · Senac)

Projeto didático Django da Doce Lia, atualmente com:
- **Três apps:** `loja` (as páginas da loja), `cardapio` (o cardápio) e `contas` (cadastro, perfil e endereços), registrados no `settings.py`.
- **Cadastro de clientes:** nome, e-mail, telefone e endereços ficam associados à conta no banco.
- Clientes logados podem escolher um endereço salvo ou cadastrar outro durante a encomenda ou no carrinho.
- O painel do carrinho permanece aberto ao navegar entre páginas, e editar itens não apaga os dados preenchidos para a encomenda.
- Ações de carrinho, encomendas e conta atualizam o conteúdo sem recarregar a página; formulários tradicionais preservam a posição ao retornar com erros.
- **Login** para clientes e equipe; a área de pedidos continua restrita à equipe.
- **Produtos e encomendas** persistidos no banco e gerenciáveis pelo admin.
- Formulário de encomenda validado pelo Django e protegido por CSRF.

---

## 1. Coloque o projeto no seu computador

1. Extraia o `.zip` numa pasta sua (ex.: `Documentos\uc3`).
2. No VS Code: **Arquivo › Abrir Pasta** e escolha `doce-lia-sistema` (a pasta onde está o `manage.py`).
3. Abra um terminal **cmd** no VS Code (no `+` do terminal, escolha *Command Prompt*).

## 2. Confira o Python

```
py -0p
```

Precisa aparecer o **3.12, 3.13 ou 3.14** (recomendado: 3.14). O 3.15 ainda não funciona com o Django 5.2. Só tem 3.11 ou menos? Veja **Python antigo**, no fim.

## 3. Crie o ambiente e instale o Django

```
py -3.14 -m venv .venv
.venv\Scripts\activate.bat
python --version
pip install -r requirements.txt
```

Troque o `3.14` pela versão que apareceu no `py -0p`. No VS Code: `Ctrl+Shift+P` › **Python: Select Interpreter** › o que termina em `.venv\Scripts\python.exe`.

## 4. Confira se tudo funciona

```
python manage.py check
python manage.py migrate
python manage.py runserver
```

O `check` diz `no issues (0 silenced)`; o `migrate` diz `No migrations to apply.` (o banco já vem pronto). Abra as páginas da tabela abaixo.

## 5. Crie o seu superusuário

O banco vem **sem nenhum usuário**. Com o servidor parado:

```
python manage.py createsuperuser
```

Use o superusuário para acessar o `/admin/` e a área **Pedidos**. Clientes podem criar a própria conta em `/contas/cadastro/`; seus dados e endereços ficam associados ao usuário no banco.

---

## As páginas

| Endereço | Página | App | O que tem |
|---|---|---|---|
| `/` | Início | loja | Destaque, 3 produtos do cardápio e como encomendar |
| `/cardapio/` | Cardápio | cardapio | Um cartão por produto (`{% for %}`) e filtro por categoria (`?categoria=pote`) |
| `/carrinho/` | Carrinho | loja | Adiciona e remove produtos; mantém os dados do checkout ao editar itens |
| `/encomenda/` | Encomenda | loja | Formulário e histórico; pedidos comuns reabrem no carrinho lateral, e bolos de festa preenchem o formulário com confirmação antes de gravar |
| `/sobre/` | Sobre | loja | A história da Doce Lia (fictícia) |
| `/contas/cadastro/` | Criar conta | contas | Cadastro de cliente e entrada automática |
| `/contas/login/` | Entrar | contas | Login de clientes e equipe |
| `/contas/minha-conta/` | Minha conta | contas | Editar perfil e gerenciar endereços |
| `/contas/alterar-senha/` | Alterar senha | contas | Atualizar a senha da conta autenticada |
| `/pedidos/` | Pedidos | loja | Painel da equipe com faturamento por zona, filtros e atualização de status via AJAX, sem recarregar a página |
| `/design-system/` | Design System | loja | Cores, fontes, botões, cartões, formulário e tabela |
| `/cardapio/api/todos_produtos` | API | cardapio | JSON com produtos, preços e disponibilidade |
| `/admin/` | Admin | Django | Cadastro de produtos e gerenciamento de encomendas |
| qualquer outro | 404 | — | Página de erro da Doce Lia (aparece só com `DEBUG = False`) |

As imagens enviadas no cadastro de produtos pelo admin ficam em `media/produtos/`. Ao substituir a imagem ou excluir o produto, o arquivo anterior também é removido.

## O Design System

O site usa uma identidade visual em tons de cereja e rosa suave, com títulos em Cormorant Garamond, textos em Nunito e a foto local `static/img/hero-doces.jpg` no destaque inicial. As fontes são carregadas do Google Fonts; sem conexão, entram as fontes de reserva do sistema.

- **Tokens em `static/css/tokens.css`:** cores (`--cor-principal`, `--cor-destaque`...), fontes, espaços (`--esp-4`...) e cantos (`--raio`).
- **Componentes em `static/css/ds.css`:** estilos globais e componentes compartilhados.
- **Ajustes visuais em `static/css/estilo.css`:** estilos específicos das páginas.
- **Componentes:** `.btn`, `.btn--secundario`, `.cartao`, `.selo`, `.alerta`, `.campo`, `.tabela`, `.grade`, `.filtros`.

Para mudar a paleta e as fontes em todo o site, edite as variáveis em **`static/css/tokens.css`**. Os estilos específicos em **`static/css/estilo.css`** carregam depois e podem ajustar componentes ou páginas. Veja tudo funcionando em `/design-system/`.

## O caminho de cada pedido

```
navegador → config/urls.py ─┬─ admin/        → admin do Django
                            ├─ contas/       → cadastro, perfil e autenticação do Django
                            ├─ cardapio/     → cardapio/urls.py → cardapio/views.py → cardapio/cardapio.html
                            └─ (o resto)     → loja/urls.py     → loja/views.py     → loja/*.html
                                                               └→ loja/carrinho.py (regras e sessão do carrinho)
todas as páginas: {% extends "base.html" %} → partials/_navbar.html + _footer.html
```

## A pasta

```
doce-lia-sistema/
├── manage.py · requirements.txt · db.sqlite3 · rodar_sql.py
├── README.md · COMANDOS-DJANGO.md
├── config/
│   ├── settings.py        ← apps loja, cardapio e contas, templates, static, login
│   └── urls.py            ← admin/, contas/, cardapio/ e o include da loja
├── contas/
│   ├── models.py           ← perfil, telefone e endereços salvos
│   ├── forms.py · views.py
│   ├── urls.py             ← cadastro e minha conta
│   └── login/
│       └── urls.py        ← rotas de autenticação do Django
├── loja/
│   ├── views.py · urls.py · carrinho.py
│   ├── models.py          ← encomendas e itens associados aos produtos
│   ├── admin.py           ← encomendas
│   └── templates/loja/    ← inicio, carrinho, encomenda_form, sobre, pedidos, design_system
├── cardapio/
│   ├── catalogo.py        ← catálogo didático de exemplo; as páginas usam o banco
│   ├── views.py · urls.py
│   ├── models.py          ← produtos
│   ├── admin.py           ← produtos
│   └── templates/cardapio/cardapio.html
├── templates/
│   ├── base.html
│   ├── 404.html
│   ├── partials/_navbar.html · _footer.html
│   └── registration/login.html
└── static/
    ├── css/ds.css         ← o Design System
    ├── css/estilo.css     ← a cara da sua agência
    └── img/logo.svg · pote.svg · festa.svg · sao_joao.svg
```

A pasta `.venv` **não vem no zip**: cada um cria a sua no passo 3.

## Modelo `Produto` (Encontro 14)

O Produto é do cardápio, então a classe vai em **`cardapio/models.py`** e é registrada em **`cardapio/admin.py`**. A tabela que o `migrate` cria se chama **`cardapio_produto`** (app + model). Nos slides do Encontro 14 aparece `loja_produto` porque, lá, o model estava no app loja: o nome muda, o caminho é o mesmo.

---

## Python antigo (3.11 ou menos)

O `manage.py` para com a mensagem *Este projeto precisa do Python 3.12 ou mais novo*. Para resolver:

1. Baixe o **Python 3.14** em `python.org/downloads/windows` (Windows installer 64-bit). Marque **Add python.exe to PATH**. Sem senha de administrador, desmarque *Use admin privileges*.
2. Feche e abra o terminal e confira com `py -0p`.
3. Apague o ambiente velho e refaça o passo 3: `rmdir /s /q .venv` e `py -3.14 -m venv .venv`.

Não dá para instalar nada no laboratório? Chame o professor.
