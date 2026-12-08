# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] - 2026-12-09

### Added

- Plain-text resume parser: bilingual (Chinese/English) skill dictionary
  matching, years-of-experience extraction from explicit statements and
  year ranges, education-level detection, and email/phone extraction.
- Transparent candidate scoring: skill score (required/bonus weighted),
  years score, education score, and a configurable penalty per missing
  required skill, with per-candidate readable reasons.
- A/B/C grading, deterministic batch screening, and Top-N shortlists
  with optional minimum-grade filtering.
- CSV report export and batch summary statistics (average, median,
  grade distribution, missing-required rate).
- Unit tests plus fixed-seed randomized tests checked against an
  independent brute-force reference scoring implementation.
