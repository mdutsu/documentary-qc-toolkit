# Documentary QC Toolkit

Open-source quality-control tools and checklists for independent documentary creators.

The toolkit helps a small creator or production team check a finished film before publication: technical export settings, loudness, true peak, factual-review discipline, credits and licences, captions and labels, and packaging consistency. It is designed for evidence-led long-form documentaries, but the checks are useful for interviews, explainers, podcasts with video, and other factual content.

## Why this exists

Independent documentary production often combines research, scripting, editing, graphics, sound, captions, and publishing in one person or a very small team. Small errors can survive to publication:

- a label appears before the narration supports it;
- a chart uses mixed units or a misleading heading;
- footage credit or licence information is missing;
- a QR code points to the wrong address or cannot be scanned at publication size;
- the export is too quiet, clips, or uses the wrong frame rate;
- a claim is presented more confidently than the source allows.

This project turns those recurring checks into reusable tools and templates.

## What is included

- `docqc.py` — a dependency-light Python command-line checker using FFprobe and FFmpeg.
- `docs/checklists/` — pre-export, factual-review, accessibility, and packaging checklists.
- `templates/` — claim ledger, source log, credits/licences register, and QC report templates.
- `examples/` — a sample QC report.
- `tests/` — unit tests for the report and loudness parsing logic.

## Requirements

- Python 3.10 or newer
- FFmpeg and FFprobe available on your `PATH`

Check:

```bash
python3 --version
ffmpeg -version
ffprobe -version
```

## Quick start

```bash
python3 docqc.py path/to/final-export.mp4
```

Write a Markdown report:

```bash
python3 docqc.py path/to/final-export.mp4 --report qc-report.md
```

Write JSON for automation:

```bash
python3 docqc.py path/to/final-export.mp4 --format json
```

Custom loudness target and tolerance:

```bash
python3 docqc.py film.mp4 --target-lufs -14 --lufs-tolerance 1.0 --max-true-peak -1.5
```

Skip the loudness pass when you only need stream information:

```bash
python3 docqc.py film.mp4 --skip-loudness
```

## Exit codes

- `0` — PASS: all enabled checks passed.
- `1` — FIX: one or more checks failed.
- `2` — UNVERIFIED: a required tool or input could not be checked.

A PASS from this tool is a technical check only. It does not replace factual, legal, editorial, accessibility, or rights review.

## Default technical checks

- a video stream exists;
- resolution is at least 1280×720;
- frame rate is detected and reported;
- an audio stream exists;
- audio sample rate is at least 44.1 kHz;
- integrated loudness is within tolerance of the target;
- true peak does not exceed the configured ceiling;
- duration is greater than zero.

Defaults are starting points, not universal publishing rules. Configure them for your platform and delivery specification.

## Editorial principles

1. **Evidence before presentation.** A graphic should not claim more than its source supports.
2. **Labels follow narration.** On-screen text should land on or after the words that introduce it.
3. **Authentic material first.** Representative footage must be labelled as representative.
4. **Credits are part of the film.** Record the creator, source, licence, and any required attribution before export.
5. **Verify the actual export.** Check QR codes, captions, loudness, and joins in the final file, not only in the editing timeline.
6. **Keep optional notes optional.** Separate required fixes from preferences so review verdicts stay clear.

## Project status

Early public release. The first version focuses on technical QC and review templates. Planned areas include caption timing checks, QR decode verification from extracted frames, silence/black-frame reporting, and chart-data consistency helpers.

## Contributing

Contributions are welcome, especially:

- checks that catch real publication errors;
- templates used by independent factual creators;
- accessibility improvements;
- tests and documentation;
- platform delivery presets with cited specifications.

Please read `CONTRIBUTING.md` before opening a pull request.

## Licence

MIT. See `LICENSE`.
