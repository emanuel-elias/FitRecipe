# Publicar

## O repositório

```bash
git init -b main && git add . && git commit -m "FitRecipe"
git remote add origin https://github.com/emanuel-elias/FitRecipe.git
git push -u origin main
```

O `.gitignore` já deixa de fora o `.env`, o acervo descompactado e os arquivos baixados.

Com o [GitHub CLI](https://cli.github.com), dá para criar o repositório e ligar a documentação sem abrir o site. Troque as duas últimas linhas acima por:

```bash
gh auth login -s workflow
gh repo create FitRecipe --public --source=. --remote=origin --push
gh api -X POST repos/emanuel-elias/FitRecipe/pages -f build_type=workflow
gh workflow run docs.yml
```

## Esta documentação, no GitHub Pages

1. No repositório, abra **Settings**, **Pages**, e em **Source** escolha **GitHub Actions**.
2. Em **Actions**, rode **docs-fitrecipe**, ou envie qualquer mudança em `docs/` para a branch `main`.

Ela fica em `https://emanuel-elias.github.io/FitRecipe/docs-fitrecipe/`, em inglês, com o português em `pt/`. Para ver antes, na sua máquina:

```bash
pip install -e ".[docs]"
python docs/build.py
```

## O site, com Docker

O GitHub Pages só serve arquivos prontos e não roda Python. O site precisa de um servidor que aceite contêiner, com cerca de 1 GB de memória:

```bash
docker build -t fitrecipe .
docker run -p 8000:8000 -v fitrecipe-cache:/app/.cache -v fitrecipe-accounts:/app/accounts \
  -e FIT_PROFILE=cloud -e ANTHROPIC_API_KEY=sua-chave \
  -e FIT_SITE_URL=https://seu-dominio.com fitrecipe
```

| Variável | Para que serve |
|---|---|
| `FIT_PROFILE` | Perfil de modelos |
| `FIT_SITE_URL` | Endereço público, usado no sitemap, nos links e na volta da entrada social |
| `FIT_AI_PER_HOUR` | Perguntas à IA por hora e por endereço (30) |
| `FIT_DB` | Caminho do acervo, se não for `data/recipes.db` |
| `FIT_ACCOUNTS_DB` | Caminho do banco de contas, se não for `data/accounts.db` |
| `GOOGLE_*`, `FACEBOOK_*`, `LINKEDIN_*`, `APPLE_*`, `FIT_SMTP_URL`, `FIT_MAIL_FROM` | Entrada social e e-mail. Veja [Contas](contas.md) |

## Com Kubernetes

Use se você já tem um cluster. Para um servidor só, o Docker acima basta. Os arquivos estão em `k8s/`:

| Pasta | O que cria |
|---|---|
| `k8s/base` | O site, o volume das contas, o serviço e a entrada com HTTPS |
| `k8s/ollama` | O mesmo, mais o Ollama e os modelos gratuitos |

1. Envie a imagem para um registro que o cluster alcance:

   ```bash
   docker build -t ghcr.io/emanuel-elias/fitrecipe:5.1.0 .
   docker push ghcr.io/emanuel-elias/fitrecipe:5.1.0
   ```

2. Em `k8s/base/kustomization.yaml`, troque o `FIT_SITE_URL`. Em `k8s/base/ingress.yaml`, troque `seu-dominio.com`. Se a imagem for privada, crie também um [segredo de acesso ao registro](https://kubernetes.io/docs/tasks/configure-pod-container/pull-image-private-registry/).
3. Para usar IA na nuvem, mude o `FIT_PROFILE` para `cloud` e guarde a chave em um segredo, nunca no repositório:

   ```bash
   kubectl apply -f k8s/base/namespace.yaml
   kubectl -n fitrecipe create secret generic fitrecipe-keys --from-literal=ANTHROPIC_API_KEY=sua-chave
   ```

   As chaves de [Contas](contas.md) vão no mesmo segredo.
4. Aplique e acompanhe:

   ```bash
   kubectl apply -k k8s/base        # ou k8s/ollama
   kubectl -n fitrecipe rollout status deploy/fitrecipe
   kubectl -n fitrecipe port-forward svc/fitrecipe 8000:80
   ```

5. Abra <http://127.0.0.1:8000>. Para o endereço público, o cluster precisa de um Ingress Controller e do certificado no segredo `fitrecipe-tls`.

O site roda com uma cópia só, porque as contas ficam em um arquivo SQLite. Para atender mais gente, aumente `--workers` e a CPU em `deployment.yaml`. Para ter várias cópias, as contas precisariam ir para um banco como o PostgreSQL. Ao atualizar, o site fica fora do ar por alguns segundos.

:::{note}
A imagem foi montada e testada no Docker com as mesmas restrições do cluster: sem root, disco só de leitura e sem privilégios. Os arquivos passaram na validação do formato do Kubernetes, mas ainda não foram aplicados em um cluster.
:::

## Antes de abrir ao público

- Use HTTPS, com um proxy como Caddy ou nginx na frente. Inicie com `--proxy-headers`, senão todas as pessoas dividem o mesmo limite de perguntas. Só use essa opção se ninguém alcançar o site sem passar pelo proxy.
- Faça cópia de segurança do banco de contas e publique uma política de privacidade. Veja [Contas](contas.md).
- Defina um teto de gasto no painel do provedor de IA. O limite por hora é por endereço, não no total.
- Use `/health` para saber se o processo está vivo e `/ready` para saber se o acervo abriu.
- Em um servidor com vários núcleos, use `--workers`.
