def split_list(list_object, chunk_size):
    """Split a sliceable sequence into consecutive chunks of size chunk_size.

    Inputs:
        list_object: Sequence supporting ``len()`` and slicing ``[start:stop]``.
        chunk_size: Non-zero integer step passed to ``range(0, len(...), ...)``.
            Positive values yield slices in order (final chunk may be shorter);
            negative values yield ``[]`` and ``0`` raises ``ValueError``.

    Returns:
        A new ``list`` of sliced chunks without mutating ``list_object``.
    """
    chunks = []
    for start in range(0, len(list_object), chunk_size):
        stop = start + chunk_size
        chunks.append(list_object[start:stop])
    return chunks
