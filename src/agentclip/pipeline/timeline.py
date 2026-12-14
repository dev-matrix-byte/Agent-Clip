"""Dead-air silence trimming and word timestamp remapping."""

from agentclip.models import KeepSegment, Word


def build_keep_segments(
    words: list[Word],
    clip_start: float,
    clip_end: float,
    max_gap: float = 0.45,
    edge_pad: float = 0.08,
) -> tuple[list[KeepSegment], list[Word]]:
    """Trim silences > max_gap and remap word timestamps to the new timeline."""
    clip_words = [w for w in words if w.end > clip_start and w.start < clip_end]
    if not clip_words:
        seg = KeepSegment(orig_start=clip_start, orig_end=clip_end, new_start=0.0)
        return [seg], []

    raw_blocks: list[list[float]] = []
    block_start = max(clip_start, clip_words[0].start - edge_pad)
    block_end = min(clip_end, clip_words[0].end + edge_pad)
    prev_word_end = clip_words[0].end

    for w in clip_words[1:]:
        gap = w.start - prev_word_end
        if gap <= max_gap:
            block_end = min(clip_end, max(block_end, w.end + edge_pad))
        else:
            raw_blocks.append([block_start, block_end])
            block_start = max(clip_start, w.start - edge_pad)
            block_end = min(clip_end, w.end + edge_pad)
        prev_word_end = max(prev_word_end, w.end)
    raw_blocks.append([block_start, block_end])

    # Merge any blocks that overlap after padding.
    merged: list[list[float]] = []
    for start_t, end_t in raw_blocks:
        if end_t <= start_t:
            continue
        if merged and start_t <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end_t)
        else:
            merged.append([start_t, end_t])

    segments: list[KeepSegment] = []
    new_cursor = 0.0
    for s, e in merged:
        seg = KeepSegment(
            orig_start=round(s, 3),
            orig_end=round(e, 3),
            new_start=round(new_cursor, 3),
        )
        segments.append(seg)
        new_cursor += seg.duration

    remapped: list[Word] = []
    for w in clip_words:
        for seg in segments:
            if w.end >= seg.orig_start and w.start <= seg.orig_end:
                clamped_start = max(seg.orig_start, w.start)
                clamped_end = min(seg.orig_end, w.end)
                offset_start = seg.new_start + (clamped_start - seg.orig_start)
                offset_end = seg.new_start + (clamped_end - seg.orig_start)
                remapped.append(
                    Word(
                        text=w.text,
                        start=round(max(0.0, offset_start), 3),
                        end=round(max(offset_start + 0.04, offset_end), 3),
                        confidence=w.confidence,
                    )
                )
                break

    return segments, remapped
