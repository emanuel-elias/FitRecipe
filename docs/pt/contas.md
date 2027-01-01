# Contas

Ninguém precisa de conta para buscar receitas. Com uma, as receitas salvas aparecem em todos os aparelhos da pessoa.

![Tela de entrada, com Google, Facebook, LinkedIn, Apple e e-mail](../_static/entrar.webp)

## O que dá para fazer

| Operação | A própria pessoa, em **Minha conta** | Quem administra, em **Usuários** |
|---|---|---|
| Criar | Com e-mail e senha, ou com um dos quatro serviços | Cadastra alguém, que cria a senha por um link |
| Ver | Seus dados, com opção de baixar tudo em JSON | Lista com busca por nome ou e-mail |
| Editar | Nome, e-mail, senha e contas ligadas | Nome, papel e suspensão |
| Apagar | Na hora, com a senha | Na hora, com confirmação |

O primeiro administrador é escolhido no servidor, depois de se cadastrar no site:

```bash
fitrecipe users admin voce@exemplo.com   # dá o papel; "user" no lugar de "admin" tira
fitrecipe users list                     # todas as contas
fitrecipe users link voce@exemplo.com    # link de senha nova, útil sem envio de e-mail
```

O cadastro por e-mail funciona sem configurar nada. O resto depende das chaves abaixo, que vão no arquivo `.env`.

## Endereço de volta

Cada serviço pede o endereço para onde a pessoa volta depois de entrar. Ele precisa ser idêntico, letra por letra:

| Serviço | Endereço a cadastrar |
|---|---|
| Google | `https://seu-dominio.com/auth/google/callback` |
| Facebook | `https://seu-dominio.com/auth/facebook/callback` |
| LinkedIn | `https://seu-dominio.com/auth/linkedin/callback` |
| Apple | `https://seu-dominio.com/auth/apple/callback` |

Defina também `FIT_SITE_URL=https://seu-dominio.com`. Para testar na sua máquina, deixe `FIT_SITE_URL` vazio, abra o site por `http://localhost:8000` e cadastre esse mesmo começo de endereço. A Apple não aceita `localhost`: ela só funciona num domínio com HTTPS.

Na sua máquina, os serviços sem chave aparecem apagados. Num site com `FIT_SITE_URL`, eles somem da tela.

## Google

1. Abra [Clients](https://console.developers.google.com/auth/clients), escolha um projeto e toque em **Create Client**.
2. Escolha **Web application** e cadastre o endereço de volta.
3. Copie os dois valores para `GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET`. O segredo só aparece uma vez.

Referência: [OpenID Connect do Google](https://developers.google.com/identity/openid-connect/openid-connect).

## Facebook

1. Crie um aplicativo em [Meta for Developers](https://developers.facebook.com/apps) com o **Facebook Login**.
2. Cadastre o endereço em **Valid OAuth Redirect URIs**, nas configurações do Facebook Login.
3. Em **Basic Settings**, copie o ID e a chave secreta para `FACEBOOK_APP_ID` e `FACEBOOK_APP_SECRET`.
4. Na mesma página, a Meta pede um endereço com instruções para apagar dados. Use `https://seu-dominio.com/conta`.

Em modo de desenvolvimento, só quem tem um papel no aplicativo consegue entrar. Referência: [fluxo manual de entrada](https://developers.facebook.com/documentation/facebook-login/guides/advanced/manual-flow.md).

## LinkedIn

1. Crie um aplicativo em [LinkedIn Developers](https://www.linkedin.com/developers/apps).
2. Na aba **Products**, peça **Sign in with LinkedIn using OpenID Connect**.
3. Na aba **Auth**, cadastre o endereço de volta e copie os valores para `LINKEDIN_CLIENT_ID` e `LINKEDIN_CLIENT_SECRET`.

Referência: [Sign In with LinkedIn](https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/sign-in-with-linkedin-v2).

## Apple

Exige uma inscrição paga no Apple Developer Program.

1. Crie um **App ID** com **Sign in with Apple** e, a partir dele, um **Services ID**, com seu domínio e o endereço de volta.
2. Crie uma chave com **Sign in with Apple** e baixe o arquivo `.p8`.
3. Preencha `APPLE_CLIENT_ID` (o Services ID), `APPLE_TEAM_ID`, `APPLE_KEY_ID` e `APPLE_PRIVATE_KEY` (o conteúdo do `.p8` numa linha só, com `\n` em cada quebra).

Este comando mostra a chave numa linha só:

```bash
awk '{printf "%s\\n", $0}' AuthKey_XXXXXXXXXX.p8
```

Referência: [Sign in with Apple em outras plataformas](https://developer.apple.com/documentation/signinwithapple/incorporating-sign-in-with-apple-into-other-platforms).

## Envio de e-mail

Serve para confirmar endereços e recuperar senhas. Precisa das três variáveis:

```bash
FIT_SITE_URL=https://seu-dominio.com
FIT_SMTP_URL=smtp://usuario:senha@smtp.seu-provedor.com:587
FIT_MAIL_FROM=FitRecipe <oi@seu-dominio.com>
```

Se a senha tiver símbolos como `@` ou `/`, escreva-os codificados (`%40`, `%2F`). Sem envio, as contas funcionam, mas os e-mails ficam como não confirmados.

## Como as contas são protegidas

- **Senhas** guardadas com scrypt e sal próprio, numa das configurações que a [OWASP recomenda](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html).
- **Sessões** em cookie que o JavaScript não lê. O banco guarda só o resumo de cada código, e a sessão vence 30 dias depois do último uso.
- **Entrada social** feita no servidor, sem script de terceiros na página. Cada volta é conferida por `state`, `nonce` e pelo navegador que começou, e vale uma vez.
- **Mesmo e-mail em dois serviços** só é juntado sozinho quando o serviço é dono do endereço: Apple, Gmail e Google Workspace. Nos outros casos, a pessoa entra do jeito antigo e liga o serviço em Minha conta.
- **E-mail cadastrado por outra pessoa:** quem provar ser o dono assume a conta, e quem a criou perde o acesso.
- **Tentativas** limitadas por endereço e por conta. Entrar e recuperar a senha não revelam se um e-mail tem cadastro. Criar a conta revela, porque avisa que o e-mail já existe.

## Os dados

As contas ficam em `data/accounts.db`, separadas das receitas e fora do Git. Mude o lugar com `FIT_ACCOUNTS_DB`. Faça cópia de segurança desse arquivo e guarde a cópia com o mesmo cuidado, porque ele tem nomes e e-mails. No Docker, ele fica no volume `accounts`.

O site guarda nome, e-mail, contas ligadas, datas de acesso e receitas salvas. Antes de abrir ao público, escreva uma política de privacidade que diga isso. A LGPD e as quatro empresas pedem uma.

:::{note}
A entrada social foi testada com respostas simuladas dos quatro serviços, não com chaves reais. Teste cada botão depois de preencher as chaves.
:::
