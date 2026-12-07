"""Minimal vectorized reverse-mode autograd over numpy arrays.
Enough to express a TGN: matmul, +, *, broadcast, tanh, sigmoid, relu,
softmax, gather rows, concat, sum/mean. No BPTT across the event stream:
node memory is stored as plain numpy and fed in as constant leaves, exactly
as the TGN paper detaches memory between batches."""
import numpy as np


def unbroadcast(grad, shape):
    while grad.ndim > len(shape):
        grad = grad.sum(axis=0)
    for i, s in enumerate(shape):
        if s == 1 and grad.shape[i] != 1:
            grad = grad.sum(axis=i, keepdims=True)
    return grad.reshape(shape)


class T:
    __slots__ = ("data", "grad", "_backward", "_prev", "req")

    def __init__(self, data, _children=(), req=True):
        self.data = np.asarray(data, dtype=np.float64)
        self.grad = None
        self._backward = lambda: None
        self._prev = _children
        self.req = req

    @property
    def shape(self):
        return self.data.shape

    def _acc(self, g):
        if not self.req:
            return
        self.grad = g if self.grad is None else self.grad + g

    def __add__(self, o):
        o = o if isinstance(o, T) else T(o, req=False)
        out = T(self.data + o.data, (self, o))
        def bw():
            self._acc(unbroadcast(out.grad, self.data.shape))
            o._acc(unbroadcast(out.grad, o.data.shape))
        out._backward = bw
        return out

    def __mul__(self, o):
        o = o if isinstance(o, T) else T(o, req=False)
        out = T(self.data * o.data, (self, o))
        def bw():
            self._acc(unbroadcast(out.grad * o.data, self.data.shape))
            o._acc(unbroadcast(out.grad * self.data, o.data.shape))
        out._backward = bw
        return out

    def __sub__(self, o):
        return self + (o * -1 if isinstance(o, T) else T(-np.asarray(o, float), req=False))

    def __neg__(self):
        return self * -1

    def matmul(self, o):
        out = T(self.data @ o.data, (self, o))
        def bw():
            self._acc(out.grad @ o.data.T)
            o._acc(self.data.T @ out.grad)
        out._backward = bw
        return out

    def __matmul__(self, o):
        return self.matmul(o)

    def sum(self, axis=None, keepdims=False):
        out = T(self.data.sum(axis=axis, keepdims=keepdims), (self,))
        def bw():
            g = out.grad
            if axis is not None and not keepdims:
                g = np.expand_dims(g, axis)
            self._acc(np.broadcast_to(g, self.data.shape).copy())
        out._backward = bw
        return out

    def mean(self, axis=None, keepdims=False):
        n = self.data.size if axis is None else self.data.shape[axis]
        return self.sum(axis=axis, keepdims=keepdims) * (1.0 / n)

    def relu(self):
        out = T(np.maximum(self.data, 0), (self,))
        def bw():
            self._acc(out.grad * (self.data > 0))
        out._backward = bw
        return out

    def tanh(self):
        t = np.tanh(self.data)
        out = T(t, (self,))
        def bw():
            self._acc(out.grad * (1 - t * t))
        out._backward = bw
        return out

    def sigmoid(self):
        s = 1.0 / (1.0 + np.exp(-self.data))
        out = T(s, (self,))
        def bw():
            self._acc(out.grad * s * (1 - s))
        out._backward = bw
        return out

    def gather(self, idx):
        """rows self.data[idx]; idx a numpy int array."""
        idx = np.asarray(idx)
        out = T(self.data[idx], (self,))
        def bw():
            g = np.zeros_like(self.data)
            np.add.at(g, idx, out.grad)
            self._acc(g)
        out._backward = bw
        return out

    def softmax(self, axis=-1):
        z = self.data - self.data.max(axis=axis, keepdims=True)
        e = np.exp(z)
        p = e / e.sum(axis=axis, keepdims=True)
        out = T(p, (self,))
        def bw():
            g = out.grad
            self._acc(p * (g - (g * p).sum(axis=axis, keepdims=True)))
        out._backward = bw
        return out

    def backward(self):
        topo, seen = [], set()
        def build(v):
            if id(v) in seen:
                return
            seen.add(id(v))
            for c in v._prev:
                build(c)
            topo.append(v)
        build(self)
        self.grad = np.ones_like(self.data)
        for v in reversed(topo):
            v._backward()


def concat(ts, axis=-1):
    out = T(np.concatenate([t.data for t in ts], axis=axis), tuple(ts))
    sizes = [t.data.shape[axis] for t in ts]
    def bw():
        pieces = np.split(out.grad, np.cumsum(sizes)[:-1], axis=axis)
        for t, g in zip(ts, pieces):
            t._acc(g)
    out._backward = bw
    return out


def xavier(rng, fan_in, fan_out):
    lim = np.sqrt(6.0 / (fan_in + fan_out))
    return rng.uniform(-lim, lim, size=(fan_in, fan_out))


if __name__ == "__main__":
    # gradient check vs finite differences
    rng = np.random.default_rng(0)
    W = T(xavier(rng, 4, 3)); x = T(rng.normal(size=(5, 4)), req=False)
    def f():
        h = (x @ W).tanh()
        a = h.softmax(axis=1)
        return (a * a).sum()
    W.grad = None
    y = f(); y.backward()
    ga = W.grad.copy()
    eps = 1e-6; gn = np.zeros_like(W.data)
    for i in range(4):
        for j in range(3):
            W.data[i, j] += eps; yp = f().data
            W.data[i, j] -= 2 * eps; ym = f().data
            W.data[i, j] += eps
            gn[i, j] = (yp - ym) / (2 * eps)
    print("max grad err", np.abs(ga - gn).max())
