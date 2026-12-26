# Deploying and releasing ciphercut

The website and the tool are independent: a push to `main` updates the website, a tag releases the tool. For
local use, see [SETUP.md](SETUP.md).

---

## Website

| Item | Value |
|---|---|
| Address | https://ciphercut.tanisheesh.in |
| Host | Vercel, project `ciphercut`, connected to this repository |
| Root directory | `web` |
| Runtime | Node.js 24 from `web/.nvmrc`, region `bom1`, functions stop after 30 seconds |
| Server code | `/api/health` and `/indexnow-key.txt`. Everything else is static |
| DNS and TLS | GoDaddy CNAME `ciphercut` to `cname.vercel-dns.com`, certificate from Vercel |
| Headers | Content security policy in `web/next.config.ts`, the others in `web/vercel.json` |

A pull request gets a preview, and a merge to `main` goes live. Commits that only change documents are not built.

### Variables

| Variable | Where | Sensitivity |
|---|---|---|
| `NEXT_PUBLIC_APP_URL` | Vercel, production | Public |
| `INDEXNOW_KEY` | Vercel, production and preview, and as a repository variable on GitHub | Low. The site publishes it by design |

A changed variable only takes effect after a new deployment.

### First deployment

1. Import the repository on Vercel with root directory `web`, and add the variables.
2. Run the scripts of the [setup toolkit](https://github.com/tanisheesh/setup-toolkit):

```powershell
..\setup-toolkit\scripts\setup-vercel-project.ps1 -Project "ciphercut" -RepoPath . -RootDirectory "web" -Region "bom1" -IgnoreDocsOnlyBuilds
..\setup-toolkit\scripts\setup-subdomain.ps1 -Subdomain "ciphercut" -Platform Vercel -VercelProject "ciphercut"
..\setup-toolkit\scripts\setup-search-indexing.ps1 -SiteUrl "https://ciphercut.tanisheesh.in"
```

### Check a deployment

```bash
curl -s https://ciphercut.tanisheesh.in/api/health                # "status":"ok"
curl -sI https://ciphercut.tanisheesh.in | grep -iE "content-security|x-frame|x-content-type|strict-transport|referrer"
curl -s -o /dev/null -w "%{http_code}\n" https://ciphercut.tanisheesh.in/no-such-page   # 404
# INDEXNOW_KEY tells the tests that this site has a key. Any value works
cd web && INDEXNOW_KEY=set BASE_URL=https://ciphercut.tanisheesh.in pnpm test:e2e
```

### Roll back

Open the project on Vercel, choose the last good deployment and select *Instant Rollback*. Then revert the commit on
`main` and write the bad commit and the reason into that pull request. Otherwise the next push ships the fault again.

### When something is wrong

| Problem | What to do |
|---|---|
| The footer says "System Degraded" | Open `/api/health`, then the runtime logs on Vercel |
| A build fails | Read the build log on Vercel. The live site stays on the last good deployment |
| The address does not resolve | Check the CNAME at GoDaddy. A resolver can remember a missing name for a while |
| The numbers differ from `docs/RESULTS.md` | Run `web/scripts/export_data.py`. The unit tests compare the two |
| A key has leaked | Replace it at the provider, on Vercel and in the GitHub secrets, then deploy again |

### Maintenance

- `seo-ping.yml` tells Bing and IndexNow about a change after Vercel has deployed it. It needs the repository variable
  `INDEXNOW_KEY` and the site as the homepage of the repository.
- Renovate, CodeQL, Gitleaks, a weekly maintenance report and a daily traffic count run in `.github/workflows/`.

---

## 1. What a release contains

| Artefact | Where it comes from |
|---|---|
| Source and saved results | The git tag |
| GitHub release notes | `.github/workflows/release.yml`, on a `v*` tag |
| Zenodo archive and DOI | Not part of a release. The same workflow, only when started by hand with `zenodo=true` |

The package is not published to PyPI. OpenFHE has a wheel only for recent Linux, the CPU build of PyTorch comes from
its own index, and `ciphercut choose` needs the saved results, which are in the repository and not in the package.

---

## 2. Before tagging

1. All checks in [SETUP.md](SETUP.md#4-checks) pass on a fresh clone.
2. `uv run ciphercut report` leaves `git diff docs/RESULTS.md` empty. This shows that the document
   matches the saved results.
3. The version is the same in `pyproject.toml`, `src/ciphercut/__init__.py`, `CITATION.cff` and
   `web/src/lib/site.ts`, which the release links of the website use.
4. `CHANGELOG.md` has an entry for the version.

---

## 3. Tag

```bash
git tag v0.1.0
git push origin v0.1.0
```

Pushing the tag publishes a release, so do it only when the four points above hold.

---

## 4. After tagging

- Check that the release workflow is green and the notes look right.
- If the workflow stopped before it created the release, run `gh workflow run release.yml -f tag=v0.1.0`.

### Optional: a DOI for the software

The paper has its own DOI, [10.5281/zenodo.25660828](https://doi.org/10.5281/zenodo.25660828). [10.5281/zenodo.25660827](https://doi.org/10.5281/zenodo.25660827) always leads to its newest
version. `docs/paper/zenodo.json` stores the record, so that a new version is added to it. The software has no DOI.

A DOI is permanent, so a tag does not create one. To archive the newest release on Zenodo later:

```bash
gh workflow run release.yml -f tag=v0.1.0 -f zenodo=true
```

If the upload fails, delete any unfinished draft in the Zenodo account before running it again. Then add the badge
and BibTeX entry to `README.md` and the DOI to `CITATION.cff`.

---

## 5. If a release is wrong

Do not move or delete the tag. Fix the problem, raise the patch version, and tag again. Say in
`CHANGELOG.md` which version to avoid and why. If a published number was wrong, correct it in
`docs/RESULTS.md` by rerunning the measurement, and record the change in `docs/PROTOCOL.md`.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
