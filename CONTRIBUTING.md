# Contributing

Thank you for helping independent documentary creators publish more accurate work.

## Good contributions

- A check that catches a real export, factual, accessibility, rights, or packaging error
- A template that is generic enough for other creators to reuse
- A bug fix with a test
- Clear documentation or a worked example
- A delivery preset backed by a cited platform specification

## Before opening a pull request

1. Keep private production material, unpublished scripts, personal data, and unlicensed assets out of the repository.
2. Explain the publication error your change prevents.
3. Add or update tests for code changes.
4. Run:

   ```bash
   python3 -m unittest discover -s tests -v
   ```

5. Keep required checks separate from personal preferences. Defaults should be configurable where platforms or creators reasonably differ.

## Reporting bugs

Include the command you ran, your operating system, Python and FFmpeg versions, the relevant output, and a small reproducible example where possible. Do not upload copyrighted or private film files.
