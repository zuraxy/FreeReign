"""Move work between machines without git (audio never goes into git).

- `export_handover`: copy the manifest + one primary audio file per selected track into a folder
  (USB drive / shared folder). The receiving machine uses that folder as its songs root.
- `merge_library`: import analysis results produced on another machine. A result is accepted only
  if its stamp's `source_hash` equals the local track's primary-source sha256, so a result can
  never be attached to different audio. A person's `overrides.json` travels too, but only to a
  track that has none locally: an existing one is never edited or overwritten, and a different
  one is reported for a person to reconcile. Cached reference lyrics (`_lyrics_ref/`, Q7) travel
  the same way, because lyrics stamps include them.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from rdj.config import MANIFEST_NAME, Paths
from rdj.manifest import SourceResolver, read_manifest
from rdj.store import Library, read_json


@dataclass
class HandoverReport:
    tracks: int = 0
    copied: int = 0
    skipped_existing: int = 0
    missing: list[str] = field(default_factory=list)
    bytes_total: int = 0


def export_handover(
    paths: Paths, dest: Path, selection: str = "mvp", dry_run: bool = False
) -> HandoverReport:
    tracks = read_manifest(paths.manifest)
    resolver = SourceResolver(paths.songs_root)
    report = HandoverReport()
    if not dry_run:
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(paths.manifest, dest / MANIFEST_NAME)
    for t in tracks:
        if selection == "mvp" and not t.mvp:
            continue
        report.tracks += 1
        # The copy keeps the on-disk file name; the receiving ingest resolves it by ID3 tag too.
        rel = resolver.primary(t)
        if rel is None:
            report.missing.append(f"{t.artists} - {t.title}")
            continue
        src = paths.songs_root / rel
        size = src.stat().st_size
        report.bytes_total += size
        target = dest / rel
        if target.is_file() and target.stat().st_size == size:
            report.skipped_existing += 1
            continue
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
        report.copied += 1
    return report


@dataclass
class MergeReport:
    imported: int = 0
    already_current: int = 0
    unknown_track: int = 0
    hash_mismatch: int = 0
    overrides_copied: int = 0
    overrides_same: int = 0
    overrides_kept_yours: int = 0  # a different local overrides.json exists; left untouched
    overrides_other_audio: int = 0  # the source track was analyzed from different audio
    references_copied: int = 0
    references_same: int = 0
    references_kept_yours: int = 0
    details: list[str] = field(default_factory=list)


def _merge_reference(
    track_id: str, source_root: Path, dest: Library, report: MergeReport, dry_run: bool
) -> None:
    """Copy another machine's cached reference lyrics (Q7) only where none exists. Lyrics stamps
    include the reference, so without it merged lyrics would look stale and be redone."""
    src = Library(source_root).reference_lyrics_path(track_id)
    if not src.is_file():
        return
    target = dest.reference_lyrics_path(track_id)
    if target.is_file():
        if read_json(target) == read_json(src):
            report.references_same += 1
        else:
            report.references_kept_yours += 1
            report.details.append(
                f"{track_id}: your reference lyrics differ from the incoming ones; kept yours"
            )
        return
    if not dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(f".{target.name}.merge.tmp")
        shutil.copy2(src, tmp)
        tmp.replace(target)
    report.references_copied += 1


def _merge_overrides(
    tdir: Path, dest: Library, local_hash: str, report: MergeReport, dry_run: bool
) -> None:
    """Copy another machine's overrides.json only where none exists (engine invariant 4)."""
    src = tdir / "overrides.json"
    if not src.is_file():
        return
    source_track = read_json(tdir / "track.json") or {}
    if (source_track.get("primary_source") or {}).get("sha256") != local_hash:
        # Corrections such as a beat grid only make sense for the audio they were made on.
        report.overrides_other_audio += 1
        report.details.append(f"{tdir.name}/overrides.json: different source audio, skipped")
        return
    target = dest.track_dir(tdir.name) / "overrides.json"
    if target.is_file():
        if read_json(target) == read_json(src):
            report.overrides_same += 1
        else:
            report.overrides_kept_yours += 1
            report.details.append(
                f"{tdir.name}/overrides.json: yours differs from the incoming one; kept yours, "
                f"compare with {src}"
            )
        return
    if not dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(".overrides.json.merge.tmp")
        shutil.copy2(src, tmp)
        tmp.replace(target)
    report.overrides_copied += 1


def merge_library(source_root: Path, dest: Library, dry_run: bool = False) -> MergeReport:
    report = MergeReport()
    if not source_root.is_dir():
        raise FileNotFoundError(f"source library not found: {source_root}")
    for tdir in sorted(
        p for p in source_root.iterdir() if p.is_dir() and not p.name.startswith(("_", "."))
    ):
        local = dest.load_track(tdir.name)
        if not local or not local.get("primary_source"):
            report.unknown_track += 1
            continue
        local_hash = local["primary_source"]["sha256"]
        _merge_overrides(tdir, dest, local_hash, report, dry_run)
        # Before the analysis JSON, so a merged lyrics result is never fresh without its input.
        _merge_reference(tdir.name, source_root, dest, report, dry_run)
        for ajson in sorted((tdir / "analysis").glob("*.json")):
            incoming = read_json(ajson) or {}
            stamp = incoming.get("stamp") or {}
            if stamp.get("source_hash") != local_hash:
                report.hash_mismatch += 1
                report.details.append(f"{tdir.name}/{ajson.name}: different source audio, skipped")
                continue
            existing = dest.load_analysis(tdir.name, ajson.stem)
            if existing and existing.get("stamp") == stamp:
                report.already_current += 1
                continue
            if not dry_run:
                # Artifacts first, JSON last: the result only "exists" once everything is in place.
                for rel in (incoming.get("artifacts") or {}).values():
                    src = tdir / rel
                    target = dest.track_dir(tdir.name) / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    tmp = target.with_name(f".{target.name}.merge.tmp")
                    shutil.copy2(src, tmp)
                    tmp.replace(target)
                target_json = dest.analysis_json(tdir.name, ajson.stem)
                target_json.parent.mkdir(parents=True, exist_ok=True)
                tmp_json = target_json.with_name(f".{target_json.name}.merge.tmp")
                shutil.copy2(ajson, tmp_json)
                tmp_json.replace(target_json)
            report.imported += 1
    return report
