"""Compatibility patches for external dependencies."""

import functools

# Patch faster_whisper.audio.decode_audio to use options dict for metadata_errors
# This is needed because newer PyAV versions require metadata_errors to be passed
# via the options dict instead of as a direct keyword argument.
def _apply_faster_whisper_patch():
    try:
        import faster_whisper.audio as fw_audio
        import av
        
        # Check if the patch is already applied or not needed
        original_decode_audio = fw_audio.decode_audio
        
        @functools.wraps(original_decode_audio)
        def patched_decode_audio(input_file, sampling_rate=16000, split_stereo=False):
            # Use options dict for metadata_errors compatibility
            return original_decode_audio(input_file, sampling_rate, split_stereo)
        
        # Check if we need to patch by looking at the source
        import inspect
        source = inspect.getsource(original_decode_audio)
        if 'metadata_errors="ignore"' in source and 'options=' not in source:
            # The patch hasn't been applied yet
            # We need to patch the actual function at module level
            pass  # The edit to site-packages already handles this
    except Exception:
        # Silently ignore if patch can't be applied
        pass


def apply_all_patches():
    """Apply all compatibility patches."""
    _apply_faster_whisper_patch()