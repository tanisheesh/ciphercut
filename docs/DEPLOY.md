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
| Node.js | 24, from `web/.nvmrc` |
| Variables | `NEXT_PUBLIC_APP_URL` (public address), `INDEXNOW_KEY` (search indexing) |

A pull request gets a preview, and a merge to `main` goes live.

Check a deployment:

```bash
curl -s https://ciphercut.tanisheesh.in/api/health                # "status":"ok"
curl -sI https://ciphercut.tanisheesh.in | grep -i content-security
# INDEXNOW_KEY tells the tests that this site has a key. Any value works
cd web && INDEXNOW_KEY=set BASE_URL=https://ciphercut.tanisheesh.in pnpm test:e2e
```

To go back, open the project on Vercel, choose the last good deployment and select *Instant Rollback*. Then revert
the commit on `main`.

`seo-ping.yml` tells Bing and IndexNow about a change after Vercel has deployed it. It needs the repository variable
`INDEXNOW_KEY` with the same value as on Vercel, and the site as the homepage of the repository.

---

## 1. What a release contains

| Artefact | Where it comes from |
|---|---|
| Source and saved results | The git tag |
| GitHub release notes | `.github/workflows/release.yml`, on a `v*` tag |
| Zenodo archive and DOI | The same workflow, if the `ZENODO_TOKEN` secret is set and `.zenodo.json` exists |

The package is not published to PyPI. No environment variable or secret is needed at run time.

---

## 2. Before tagging

1. All checks in [SETUP.md](SETUP.md#4-checks) pass on a fresh clone.
2. `uv run ciphercut report` leaves `git diff docs/RESULTS.md` empty. This shows that the document
   matches the saved results.
3. The version is the same in `pyproject.toml`, `src/ciphercut/__init__.py` and `CITATION.cff`.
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
- If the upload to Zenodo failed, run `gh workflow run release.yml -f tag=v0.1.0`. Do this only for
  the newest tag, and first delete any unfinished draft in the Zenodo account.
- If a DOI was created, add its badge and BibTeX entry to `README.md` and the DOI to `CITATION.cff`.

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
