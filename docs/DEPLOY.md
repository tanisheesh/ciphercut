# Releasing ciphercut

ciphercut is a research command-line tool. There is nothing to host. This guide covers cutting a release
and archiving it. For local use, see [SETUP.md](SETUP.md).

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
