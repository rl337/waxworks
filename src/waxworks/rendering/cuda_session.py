"""Bound the lifetime of shared CUDA geometry, lookup tables and binaries."""


class CudaSession:
    """Submit independent shutter samples to one verified worker per group.

    A group can cover several pairs. Its worker compiles once, keeps the
    device context and shared inputs alive, and returns a checksummed batch.
    Nothing survives remote cleanup. Flush before a duplicate time because
    some workers key captured data by timestamp. Preserve input order.

    The UHD volume worker returns 35,251,200 bytes per sample. Eight fit
    under the transport's 300 MB ceiling. Larger batches would also extend
    contention and cancellation delays. Keep the portable default of two.
    On GB10, frames 384 through 387 took 63.39 and 62.97 seconds with pairs
    and 48.05 and 47.87 seconds with groups of eight. All four decoded RGB
    frames matched. These timings include verified transfers and compositing,
    excluding initial preparation and movie encoding.
    """

    @staticmethod
    def reply_budget(samples: int, sample_bytes: int) -> int:
        """Reserve headers as well as the exact number of returned image bytes."""
        if type(samples) is not int or not 1 <= samples <= 8:
            raise ValueError("Expected one to eight samples")
        if type(sample_bytes) is not int or not 0 < sample_bytes:
            raise ValueError("Invalid sample size")
        limit = 4096 + samples * sample_bytes
        if limit > 300_000_000:
            raise ValueError("Session exceeds transport capacity")
        return limit

    def groups(self, times, size=2):
        """Keep a partial tail, and let a failure stop subsequent submissions."""
        if type(size) is not int or size not in (2, 4, 6, 8):
            raise ValueError("Invalid session size")
        group = []
        for t in times:
            if t in group:
                yield tuple(group)
                group.clear()
            group.append(t)
            if len(group) == size:
                yield tuple(group)
                group.clear()
        if group:
            yield tuple(group)
