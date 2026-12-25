# File-size checker fixtures

Reference answers for the shared file-size checker that will be added to this repository. They follow the [contract](https://github.com/Irvantri-Standards/standards-design/issues/454) in Standards Design. The checker itself is not here yet.

| File | Content |
| --- | --- |
| `fixture_repo.py` | Builds one fixed Git repository. Its commits are the same on every machine |
| `policies/` | The policies of Design, Array Framework and Pageworks, as copied on 2026-12-25 |
| `recorded.json` | What each repository's own checker answered. `sources` gives each checker's `SHA-256` digest. `same as` names an earlier case with an identical answer |
| `intended.json` | The only cases where the shared checker must answer differently, and the text its error messages must contain |
| `record.py` | Runs the three existing checkers again, to write `recorded.json` or compare with it |

The shared checker passes when, for each policy, every case matches `intended.json` where it is listed there and `recorded.json` otherwise. No case may print a Python traceback. Never write `recorded.json` from the shared checker.

To compare the recorded answers with checkouts of the three repositories that still have their own checker:

```sh
python3 tests/file_maintainability/record.py --check \
  --design ../standards-design --array-framework ../standards-array-framework --pageworks ../standards-pageworks
```

It needs Python 3.12 or later, Git and symbolic link support.
