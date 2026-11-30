# Security Policy

## Supported versions

Only the latest release receives fixes. The app updates itself, so please make sure you are on
the [latest release](https://github.com/eliezercarsoni/ditar/releases/latest) before reporting.

## Reporting a vulnerability

**Please do not open a public issue for security problems.**

Report privately through GitHub:
[**Report a vulnerability**](https://github.com/eliezercarsoni/ditar/security/advisories/new).

Include what you found, how to reproduce it, and the impact you see. You will get a first
response within 7 days.

Areas of particular interest:

- the update mechanism (`updater.py`: release check, download and delta apply);
- anything that could make audio, transcripts or history leave the machine;
- the global keyboard hook and text injection (`ditar.py`).
