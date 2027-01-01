# Publishing

## The repository

```bash
git init -b main && git add . && git commit -m "FitRecipe"
git remote add origin https://github.com/emanuel-elias/FitRecipe.git
git push -u origin main
```

`.gitignore` already leaves out `.env`, the unpacked collection and downloaded files.

With the [GitHub CLI](https://cli.github.com), you can create the repository and turn on the docs without opening the website. Replace the last two lines above with:

```bash
gh auth login -s workflow
gh repo create FitRecipe --public --source=. --remote=origin --push
gh api -X POST repos/emanuel-elias/FitRecipe/pages -f build_type=workflow
gh workflow run docs.yml
```

## These docs, on GitHub Pages

1. In the repository, open **Settings**, **Pages**, and under **Source** choose **GitHub Actions**.
2. Under **Actions**, run **docs-fitrecipe**, or push any change in `docs/` to the `main` branch.

They end up at `https://emanuel-elias.github.io/FitRecipe/docs-fitrecipe/`. To preview them on your machine:

```bash
pip install -e ".[docs]"
sphinx-build -W -b html docs docs/_build/docs-fitrecipe
```

## The site, with Docker

GitHub Pages only serves ready-made files and does not run Python. The site needs a server that takes a container, with about 1 GB of memory:

```bash
docker build -t fitrecipe .
docker run -p 8000:8000 -v fitrecipe-cache:/app/.cache -v fitrecipe-accounts:/app/accounts \
  -e FIT_PROFILE=cloud -e ANTHROPIC_API_KEY=your-key \
  -e FIT_SITE_URL=https://your-domain.com fitrecipe
```

| Variable | What it does |
|---|---|
| `FIT_PROFILE` | Model profile |
| `FIT_SITE_URL` | Public address, used in the sitemap, in links and in the social sign-in callback |
| `FIT_AI_PER_HOUR` | AI questions per hour and per address (30) |
| `FIT_DB` | Path of the collection, if not `data/recipes.db` |
| `FIT_ACCOUNTS_DB` | Path of the accounts database, if not `data/accounts.db` |
| `GOOGLE_*`, `FACEBOOK_*`, `LINKEDIN_*`, `APPLE_*`, `FIT_SMTP_URL`, `FIT_MAIL_FROM` | Social sign-in and email. See [Accounts](accounts.md) |

## With Kubernetes

Use it if you already have a cluster. For a single server, the Docker above is enough. The files are in `k8s/`:

| Folder | What it creates |
|---|---|
| `k8s/base` | The site, the accounts volume, the service and the HTTPS entry |
| `k8s/ollama` | The same, plus Ollama and the free models |

1. Push the image to a registry the cluster can reach:

   ```bash
   docker build -t ghcr.io/emanuel-elias/fitrecipe:5.1.0 .
   docker push ghcr.io/emanuel-elias/fitrecipe:5.1.0
   ```

2. In `k8s/base/kustomization.yaml`, replace `FIT_SITE_URL`. In `k8s/base/ingress.yaml`, replace `seu-dominio.com`. If the image is private, also create a [registry access secret](https://kubernetes.io/docs/tasks/configure-pod-container/pull-image-private-registry/).
3. To use cloud AI, change `FIT_PROFILE` to `cloud` and keep the key in a secret, never in the repository:

   ```bash
   kubectl apply -f k8s/base/namespace.yaml
   kubectl -n fitrecipe create secret generic fitrecipe-keys --from-literal=ANTHROPIC_API_KEY=your-key
   ```

   The [Accounts](accounts.md) keys go in the same secret.
4. Apply and follow:

   ```bash
   kubectl apply -k k8s/base        # or k8s/ollama
   kubectl -n fitrecipe rollout status deploy/fitrecipe
   kubectl -n fitrecipe port-forward svc/fitrecipe 8000:80
   ```

5. Open <http://127.0.0.1:8000>. For the public address, the cluster needs an Ingress Controller and the certificate in the `fitrecipe-tls` secret.

The site runs as a single copy, because accounts live in an SQLite file. To serve more people, raise `--workers` and the CPU in `deployment.yaml`. Running several copies would require moving accounts to a database such as PostgreSQL. During an update the site is down for a few seconds.

:::{note}
The image was built and tested in Docker under the same restrictions as the cluster: no root, read-only disk and no privileges. The files passed Kubernetes schema validation but have not been applied to a cluster yet.
:::

## Before opening it to the public

- Use HTTPS, with a proxy such as Caddy or nginx in front. Start with `--proxy-headers`, or everyone will share the same question limit. Only use that option if nobody can reach the site without going through the proxy.
- Back up the accounts database and publish a privacy policy. See [Accounts](accounts.md).
- Set a spending cap in your AI provider's console. The hourly limit is per address, not overall.
- Use `/health` to know the process is alive and `/ready` to know the collection is open.
- On a server with several cores, use `--workers`.
