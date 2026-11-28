"""Wire backend.matching_conf_thr to the threshold that actually filters correspondences.

The pinned vendor file is never modified. The public alignment function's globals
are copied per invocation and only the `prepare_canonical_data` lookup is replaced,
so vendor bytes, the vendor module and its module globals stay untouched.
"""
from types import FunctionType


class ConfThresholdInjection:
    """Inject min_conf_thr into the pinned prepare_canonical_data call site."""

    def __init__(self, alignment, threshold):
        if not isinstance(alignment, FunctionType):
            raise TypeError('Alignment must be a Python function')
        if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
            raise TypeError('matching_conf_thr must be a real number')
        if threshold < 0 or threshold != threshold:
            raise TypeError('matching_conf_thr must be finite and nonnegative')
        if 'prepare_canonical_data' not in alignment.__code__.co_names:
            raise TypeError('Alignment does not call prepare_canonical_data')
        original = alignment.__globals__.get('prepare_canonical_data')
        if not isinstance(original, FunctionType):
            raise TypeError('Pinned prepare_canonical_data lookup is missing')
        self._original = original
        self._threshold = float(threshold)
        self.calls = 0
        self.seen_thresholds = []
        globals_copy = dict(alignment.__globals__)
        globals_copy['prepare_canonical_data'] = self._call
        self.alignment = FunctionType(alignment.__code__, globals_copy,
                                      alignment.__name__, alignment.__defaults__,
                                      alignment.__closure__)
        self.alignment.__kwdefaults__ = (None if alignment.__kwdefaults__ is None
                                         else dict(alignment.__kwdefaults__))

    def _call(self, *args, **kwargs):
        kwargs.setdefault('min_conf_thr', self._threshold)
        self.calls += 1
        self.seen_thresholds.append(kwargs['min_conf_thr'])
        print('[reconlab] prepare_canonical_data(min_conf_thr=%r)'
              % kwargs['min_conf_thr'], flush=True)
        return self._original(*args, **kwargs)

    def metadata(self):
        return {'basis': 'per_invocation_globals_copy',
                'injected_key': 'prepare_canonical_data',
                'min_conf_thr': self._threshold,
                'calls': self.calls,
                'vendor_bytes_modified': False,
                'vendor_module_globals_modified': False}
