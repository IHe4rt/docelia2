# regras_ci.md · Regras de CI/CD do doce-lia-sistema

> Este arquivo é para **assistentes de IA** (Claude, Copilot, ChatGPT etc.) e para quem trabalha neste repositório.
> Antes de propor ou fazer qualquer mudança, leia e siga estas regras.
> Projeto de aula do Senac (UC4 · Publicar aplicações web). O aluno é o dono do repositório e quem decide.

---

## 1. Como o projeto vai para o ar

```
branch  →  Pull Request  →  CI (ci.yml) verde  →  merge na main  →  CD (workflow da Azure)  →  site no ar
```

| Peça | Arquivo | Quando roda | O que faz |
|---|---|---|---|
| **CI** | `.github/workflows/ci.yml` | em todo Pull Request para a `main` | instala o `requirements.txt`, roda `check`, `makemigrations --check`, `collectstatic` e `test` |
| **CD** | `.github/workflows/main_doce-lia-<nome>.yml` | em todo push/merge na `main` | faz o build e publica na Azure App Service |

- Site no ar: `https://doce-lia-<nome>.azurewebsites.net`
- Hospedagem: Azure App Service (Linux, Python 3.14), banco **PostgreSQL** da Azure.
- No PC do aluno: **SQLite** (`db.sqlite3`), com `DEBUG` ligado.

---

## 2. Regras de ouro (nunca quebre)

1. **Nunca faça commit ou push direto na `main`.** Toda mudança vai numa branch nova e vira um Pull Request.
2. **Só sugira o merge com o CI verde.** Se o CI falhou, corrija na mesma branch, sem desligar nem apagar testes.
3. **Nunca escreva segredos no código, no README, em commits, em issues ou em PRs.** Isso vale para:
   - `DJANGO_SECRET_KEY`, `DBPASS`, senhas, tokens;
   - e-mails ou dados pessoais reais.
   Segredos ficam **só** nas Variáveis de ambiente da Azure.
4. **Nunca suba** `db.sqlite3`, `.venv/`, `staticfiles/`, `__pycache__/` nem arquivos `.env`. Confira o `.gitignore`.
5. **Não edite nem apague o workflow da Azure** (`main_doce-lia-<nome>.yml`). Ele foi gerado pelo Centro de Implantação.
6. **Não altere o `ci.yml`** para "passar à força": não remova passos, não use `continue-on-error`, não comente testes. Mudança no CI só com pedido explícito do aluno ou do professor.
7. **Só dados fictícios** no site, no banco, nos testes e nos exemplos (nomes, telefones, e-mails de exemplo, como `donalia@exemplo.com`).
8. **Primeira linha de todo arquivo que a IA escrever ou alterar:** `# Ajuda: <quem ajudou>` (ou `{# Ajuda: ... #}` em templates HTML). Exemplo: `# Ajuda: Claude`. É critério de avaliação do curso.

---

## 3. Fluxo que a IA deve seguir em cada mudança

1. **Entender o pedido** e dizer ao aluno, em português simples, o que vai mudar e em quais arquivos.
2. **Criar uma branch** com nome curto, sem acento e com hífen, por exemplo `muda-boas-vindas` ou `corrige-css-cardapio`.
3. **Fazer a mudança mínima** que resolve o pedido. Não refatore o que não foi pedido.
4. **Rodar localmente, nesta ordem**, e só seguir se tudo passar:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   python manage.py collectstatic --noinput
   python manage.py test
   ```
5. **Commit** com mensagem em português, no imperativo e curta, por exemplo `Muda o texto de boas-vindas`.
6. **Abrir o Pull Request para a `main`** com:
   - **Título:** igual à mensagem do commit.
   - **Descrição:** o que mudou, por quê e como testar (quais páginas abrir).
   - **Checklist:**
     - [ ] testes passando no PC
     - [ ] sem segredos no código
     - [ ] migração criada (se mudou model)
7. **Esperar o CI.** Se ficar ✗ vermelho:
   - leia o passo que falhou;
   - explique o erro ao aluno;
   - corrija na mesma branch.
8. **Com o CI ✓ verde, o merge é decisão do aluno.** Depois do merge:
   - acompanhar o deploy na aba Actions até o ✓ verde (de 5 a 8 minutos);
   - conferir o site no ar.
9. **Se mudou algum `models.py`**, lembre o aluno de rodar no SSH do site, na Azure, depois do deploy:
   ```bash
   python manage.py migrate
   ```

---

## 4. Padrões obrigatórios do `settings.py`

Não remova nem altere estes trechos, porque são eles que fazem o projeto funcionar no PC **e** na Azure:

```python
import os

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "django-insecure-so-para-o-meu-pc")
DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"

ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
CSRF_TRUSTED_ORIGINS = []
if "WEBSITE_HOSTNAME" in os.environ:            # a Azure cria sozinha
    ALLOWED_HOSTS.append(os.environ["WEBSITE_HOSTNAME"])
    CSRF_TRUSTED_ORIGINS.append("https://" + os.environ["WEBSITE_HOSTNAME"])

# MIDDLEWARE: "whitenoise.middleware.WhiteNoiseMiddleware" logo abaixo do SecurityMiddleware

if "DBHOST" in os.environ:                      # na Azure: PostgreSQL
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": os.environ["DBHOST"], "NAME": os.environ["DBNAME"],
        "USER": os.environ["DBUSER"], "PASSWORD": os.environ["DBPASS"],
        "OPTIONS": {"sslmode": "require"},
    }}
else:                                           # no PC: SQLite
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3",
                             "NAME": BASE_DIR / "db.sqlite3"}}

STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
```

**Variáveis de ambiente na Azure** (os nomes são exatos; a IA nunca deve sugerir os valores secretos):
`DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DBHOST`, `DBNAME`, `DBUSER`, `DBPASS`.
A `WEBSITE_HOSTNAME` é criada pela Azure, então não cadastre.

---

## 5. Dependências (`requirements.txt`, na raiz)

- Precisa conter pelo menos: `Django`, `whitenoise`, `psycopg[binary]` e `gunicorn`.
- Instalou um pacote novo? Atualize com `pip freeze > requirements.txt` **na mesma branch** do PR.
- Não troque a versão do Django sem pedido explícito.

---

## 6. Testes

- Os testes ficam em `<app>/tests.py` (por exemplo `loja/tests.py`), com `django.test.TestCase`.
- **Toda página nova ganha pelo menos um teste** que confere se ela abre (`status_code == 200`). Se a página exigir login, o teste confere o redirecionamento para `/contas/login/`.
- Use `reverse("nome-da-rota")` em vez de escrever o endereço na mão.
- Nunca apague um teste que está falhando para "deixar verde": corrija o código ou explique ao aluno por que o teste precisa mudar.

---

## 7. Erros comuns e o que a IA deve fazer

| Sintoma | Causa provável | Ação |
|---|---|---|
| CI ✗ em "Instalar as dependências" | pacote faltando ou versão errada | ajustar o `requirements.txt` |
| CI ✗ em `makemigrations --check` | model mudou sem migração | `python manage.py makemigrations`, commit na branch |
| CI ✗ em `collectstatic` | `STATICFILES_DIRS` aponta para pasta inexistente | ajustar ou remover a linha |
| CI ✗ em `test` com `NoReverseMatch` | nome de rota diferente no `urls.py` | usar o `name=` correto no teste |
| Site no ar com erro 400 `DisallowedHost` | falta o bloco `WEBSITE_HOSTNAME` | restaurar o padrão da seção 4 |
| Erro 403 CSRF no login do admin | falta `CSRF_TRUSTED_ORIGINS` | restaurar o padrão da seção 4 |
| Site sem CSS no ar | WhiteNoise fora do `MIDDLEWARE` ou sem `STATIC_ROOT` | restaurar o padrão da seção 4 |
| `relation ... does not exist` no ar | `migrate` não rodou no banco da Azure | orientar: SSH → `python manage.py migrate` |
| `password authentication failed` | `DBUSER`/`DBPASS` errados na Azure | orientar a conferir as variáveis (sem pedir a senha) |
| Push recusado na `main` | proteção da branch funcionando | criar branch e abrir PR |

---

## 8. O que a IA NÃO deve fazer

- Pedir, mostrar, repetir ou "adivinhar" senhas, a `SECRET_KEY` ou o `DBPASS`.
- Desligar a proteção da `main`, o CI ou o HTTPS.
- Fazer o merge sem o aluno pedir.
- Criar recursos na Azure, mudar o plano ou mexer no banco de outro aluno.
- Mudar arquivos fora do que o pedido exige.
