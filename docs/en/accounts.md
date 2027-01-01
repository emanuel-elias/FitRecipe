# Accounts

Nobody needs an account to search recipes. With one, saved recipes show up on all of a person's devices.

![Sign-in screen with Google, Facebook, LinkedIn, Apple and email](../_static/sign-in.webp)

## What people can do

| Operation | The person, in **My account** | An administrator, in **Users** |
|---|---|---|
| Create | With email and password, or one of the four services | Adds someone, who creates a password through a link |
| Read | Their data, with a full JSON download | A list searchable by name or email |
| Update | Name, email, password and connected accounts | Name, role and suspension |
| Delete | Right away, with the password | Right away, after confirming |

The first administrator is chosen on the server, after registering on the site:

```bash
fitrecipe users admin you@example.com   # gives the role; "user" instead of "admin" removes it
fitrecipe users list                    # every account
fitrecipe users link you@example.com    # new password link, useful without email sending
```

Email registration works with no setup. The rest depends on the keys below, which go in the `.env` file.

## Callback address

Each service asks for the address people return to after signing in. It must match exactly:

| Service | Address to register |
|---|---|
| Google | `https://your-domain.com/auth/google/callback` |
| Facebook | `https://your-domain.com/auth/facebook/callback` |
| LinkedIn | `https://your-domain.com/auth/linkedin/callback` |
| Apple | `https://your-domain.com/auth/apple/callback` |

Also set `FIT_SITE_URL=https://your-domain.com`. To test on your machine, leave `FIT_SITE_URL` empty, open the site at `http://localhost:8000` and register that same base address. Apple does not accept `localhost`: it only works on a domain with HTTPS.

On your machine, services without a key appear dimmed. On a site with `FIT_SITE_URL`, they are hidden.

## Google

1. Open [Clients](https://console.developers.google.com/auth/clients), pick a project and choose **Create Client**.
2. Choose **Web application** and register the callback address.
3. Copy both values to `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. The secret is shown only once.

Reference: [Google OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect).

## Facebook

1. Create an app in [Meta for Developers](https://developers.facebook.com/apps) with **Facebook Login**.
2. Register the address under **Valid OAuth Redirect URIs** in the Facebook Login settings.
3. In **Basic Settings**, copy the ID and the secret to `FACEBOOK_APP_ID` and `FACEBOOK_APP_SECRET`.
4. On the same page, Meta asks for an address with data deletion instructions. Use `https://your-domain.com/en/account`.

In development mode, only people with a role in the app can sign in. Reference: [manual login flow](https://developers.facebook.com/documentation/facebook-login/guides/advanced/manual-flow.md).

## LinkedIn

1. Create an app in [LinkedIn Developers](https://www.linkedin.com/developers/apps).
2. In the **Products** tab, request **Sign in with LinkedIn using OpenID Connect**.
3. In the **Auth** tab, register the callback address and copy the values to `LINKEDIN_CLIENT_ID` and `LINKEDIN_CLIENT_SECRET`.

Reference: [Sign In with LinkedIn](https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/sign-in-with-linkedin-v2).

## Apple

It requires a paid Apple Developer Program membership.

1. Create an **App ID** with **Sign in with Apple** and, from it, a **Services ID** with your domain and callback address.
2. Create a key with **Sign in with Apple** and download the `.p8` file.
3. Fill in `APPLE_CLIENT_ID` (the Services ID), `APPLE_TEAM_ID`, `APPLE_KEY_ID` and `APPLE_PRIVATE_KEY` (the `.p8` content on a single line, with `\n` at each line break).

This command prints the key on a single line:

```bash
awk '{printf "%s\\n", $0}' AuthKey_XXXXXXXXXX.p8
```

Reference: [Sign in with Apple on other platforms](https://developer.apple.com/documentation/signinwithapple/incorporating-sign-in-with-apple-into-other-platforms).

## Sending email

It is used to confirm addresses and recover passwords. It needs all three variables:

```bash
FIT_SITE_URL=https://your-domain.com
FIT_SMTP_URL=smtp://user:password@smtp.your-provider.com:587
FIT_MAIL_FROM=FitRecipe <hello@your-domain.com>
```

If the password has symbols such as `@` or `/`, write them encoded (`%40`, `%2F`). Without email sending, accounts work, but addresses stay unconfirmed.

## How accounts are protected

- **Passwords** are stored with scrypt and their own salt, in one of the settings [OWASP recommends](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html).
- **Sessions** live in a cookie JavaScript cannot read. The database keeps only a digest of each code, and a session ends 30 days after its last use.
- **Social sign-in** happens on the server, with no third-party script on the page. Each return is checked against `state`, `nonce` and the browser that started it, and works once.
- **The same email on two services** is joined automatically only when the service owns the address: Apple, Gmail and Google Workspace. Otherwise the person signs in the old way and connects the service in My account.
- **An email registered by someone else:** whoever proves they own it takes over the account, and its creator loses access.
- **Attempts** are limited per address and per account. Signing in and recovering a password do not reveal whether an email is registered. Creating an account does, because it says the email already exists.

## The data

Accounts live in `data/accounts.db`, separate from the recipes and outside Git. Change the location with `FIT_ACCOUNTS_DB`. Back that file up and keep the copy just as safe, because it holds names and emails. With Docker it lives in the `accounts` volume.

The site keeps name, email, connected accounts, access dates and saved recipes. Before opening it to the public, write a privacy policy that says so. Brazil's LGPD and the four companies ask for one.

:::{note}
Social sign-in was tested with simulated answers from the four services, not with real keys. Test each button after filling in the keys.
:::
