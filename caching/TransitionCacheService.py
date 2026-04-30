from collections import OrderedDict
from dataclasses import dataclass

from sympy import simplify


@dataclass
class CacheStats:
    hits: int = 0
    misses: int = 0
    evictions: int = 0


class _ScopedLRU:
    def __init__(self, max_size=20000):
        self.max_size = max_size
        self._store = OrderedDict()
        self.stats = CacheStats()

    def get(self, key):
        value = self._store.get(key)
        if value is None:
            self.stats.misses += 1
            return None
        self._store.move_to_end(key)
        self.stats.hits += 1
        return value

    def set(self, key, value):
        if key in self._store:
            self._store[key] = value
            self._store.move_to_end(key)
            return
        self._store[key] = value
        if len(self._store) > self.max_size:
            self._store.popitem(last=False)
            self.stats.evictions += 1

    def clear(self):
        self._store.clear()
        self.stats = CacheStats()

    def size(self):
        return len(self._store)


class TransitionCacheService:
    _active_scope = "global"
    _max_size = 20000
    _stores_by_scope = {}

    @classmethod
    def set_active_scope(cls, scope_key):
        cls._active_scope = str(scope_key or "global")
        cls._ensure_scope(cls._active_scope)

    @classmethod
    def get_active_scope(cls):
        return cls._active_scope

    @classmethod
    def clear_scope(cls, scope_key=None):
        scope = str(scope_key or cls._active_scope or "global")
        stores = cls._stores_by_scope.get(scope)
        if stores is None:
            return
        for store in stores.values():
            store.clear()

    @classmethod
    def clear_all_scopes(cls):
        for stores in cls._stores_by_scope.values():
            for store in stores.values():
                store.clear()
        cls._stores_by_scope = {}

    @classmethod
    def cache_stats(cls, namespace, scope_key=None):
        scope = str(scope_key or cls._active_scope or "global")
        store = cls._ensure_scope(scope)[namespace]
        return {
            "scope": scope,
            "namespace": namespace,
            "size": store.size(),
            "hits": store.stats.hits,
            "misses": store.stats.misses,
            "evictions": store.stats.evictions,
        }

    @classmethod
    def get_or_compute_soe_eq_transition(cls, eq_a, eq_b, compute_fn):
        key = cls._key_for_equation_pair(eq_a, eq_b)
        return cls._get_or_compute("soe_equation_transition", key, compute_fn)

    @classmethod
    def get_or_compute_linear_eq_transition(cls, step_a, step_b, compute_fn):
        key = cls._key_for_equation_pair(step_a.equation, step_b.equation)
        return cls._get_or_compute("linear_equation_transition", key, compute_fn)

    @classmethod
    def get_or_compute_expression_transition(cls, step_a, step_b, compute_fn):
        key = (
            cls._normalized_expression_signature(step_a.expression),
            cls._normalized_expression_signature(step_b.expression),
        )
        return cls._get_or_compute("linear_expression_transition", key, compute_fn)

    @classmethod
    def _get_or_compute(cls, namespace, key, compute_fn):
        scope = cls._active_scope
        store = cls._ensure_scope(scope)[namespace]
        hit = store.get(key)
        if hit is not None:
            return hit
        value = compute_fn()
        store.set(key, value)
        return value

    @staticmethod
    def _key_for_equation_pair(eq_a, eq_b):
        return (
            TransitionCacheService._normalized_equation_signature(eq_a),
            TransitionCacheService._normalized_equation_signature(eq_b),
        )

    @staticmethod
    def _normalized_equation_signature(eq):
        try:
            residual = simplify(eq.lhs - eq.rhs)
            neg = simplify(-residual)
            return min(str(residual), str(neg))
        except Exception:
            return str(eq.sympy_equation)

    @staticmethod
    def _normalized_expression_signature(expr):
        try:
            return str(simplify(expr.sympy_expression))
        except Exception:
            return str(expr.sympy_expression)

    @classmethod
    def _ensure_scope(cls, scope):
        stores = cls._stores_by_scope.get(scope)
        if stores is not None:
            return stores
        stores = {
            "soe_equation_transition": _ScopedLRU(cls._max_size),
            "linear_equation_transition": _ScopedLRU(cls._max_size),
            "linear_expression_transition": _ScopedLRU(cls._max_size),
        }
        cls._stores_by_scope[scope] = stores
        return stores
