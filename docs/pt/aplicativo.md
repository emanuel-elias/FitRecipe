# Aplicativo

O FitRecipe é um site que também funciona como aplicativo (PWA). O mesmo código abre no celular, no tablet e no computador.

| Tela | Navegação |
|---|---|
| Celular | Abas na parte de baixo |
| Tablet | Trilho de ícones na lateral |
| Computador | Barra lateral com nomes |

## Instalar

- **Android e computador:** toque em **Instalar app**, no alto da página, ou use a opção do menu do navegador.
- **iPhone e iPad:** toque em **Compartilhar** e em **Adicionar à Tela de Início**.

A instalação exige que o site esteja em um endereço com HTTPS. Em `127.0.0.1` ela também funciona, para testar.

## Sem internet

O coração guarda a receita neste aparelho, sem precisar de conta. Com uma [conta](contas.md), ela vai também para os outros. As receitas salvas, as que você já abriu e as fotos já vistas abrem sem internet. A busca e a IA precisam de conexão.

| Arquivo | O que faz |
|---|---|
| `ui/manifest.pt.webmanifest`, `ui/manifest.en.webmanifest` | Nome, ícones e atalhos do app em cada idioma |
| `ui/sw.js` | Guarda a tela, as receitas e as fotos. Mude a versão `V` quando trocar esses arquivos |
| `ui/icon-*.png` | Ícones, com uma versão recortável para o Android |

## Levar à Play Store

Não é preciso reescrever o app. O Android aceita um site instalável dentro de um aplicativo, pela [Trusted Web Activity](https://developer.chrome.com/docs/android/trusted-web-activity/quick-start).

1. Publique o site com HTTPS. Veja [Publicar](publicar.md).
2. Gere o aplicativo com o Bubblewrap, do Google:

   ```bash
   npm i -g @bubblewrap/cli
   bubblewrap init --manifest=https://seu-dominio.com/manifest.pt.webmanifest
   bubblewrap build
   ```

3. Crie `src/fitrecipe/ui/.well-known/assetlinks.json` com o nome do pacote e a impressão digital SHA-256 da chave do app. O site já serve essa pasta. Sem esse arquivo, o app abre com a barra de endereço do navegador.

   ```json
   [{"relation": ["delegate_permission/common.handle_all_urls"],
     "target": {"namespace": "android_app", "package_name": "com.seudominio.fitrecipe",
                "sha256_cert_fingerprints": ["AA:BB:..."]}}]
   ```

   Se a Play Store assinar o app por você, use a impressão digital que aparece no Play Console, e não a da chave local.
4. No Play Console, envie o pacote, as imagens da loja e uma política de privacidade. Como o app cria contas, a loja [exige um jeito de apagá-las](https://support.google.com/googleplay/android-developer/answer/13327111) dentro do app e por um link: use `https://seu-dominio.com/conta`.

Contas pessoais criadas depois de 13 de novembro de 2023 precisam de um [teste fechado com 12 pessoas por 14 dias seguidos](https://support.google.com/googleplay/android-developer/answer/14151465) antes de publicar. As regras mudam: confira a página antes de começar.

:::{note}
O projeto ainda não foi empacotado para Android. Estes são os passos que faltam.
:::
