"""Independent finite-event carry/return lifetime model; no SDK or arithmetic.

Transfers, send callbacks and receive callbacks are separate events. A transfer
copies a packet, but the sender retains its buffer lease until its own callback.
This model checks a proposed schedule, not native routes or hardware behavior.
"""
import random
import unittest


# Per-node flags: computed, east callback, west receive armed, committed, done.
# Per-link east/west flags: transferred, send callback, receive callback.
def initial(n, unsafe=False):
    nodes = [(False,) * 5 for _ in range(n)]
    nodes[0] = (True, False, unsafe, False, False)
    links = [(False,) * 3 for _ in range(n - 1)]
    return tuple(nodes), tuple(links), tuple(links)


def events(state):
    nodes, east, west = state
    n = len(nodes)
    result = []
    for x in range(n - 1):
        e = east[x]
        if nodes[x][0] and not e[0]:
            result.append(('E_TRANSFER', x))
        if e[0] and not e[1]:
            result.append(('E_SEND_CB', x))
        if e[0] and not e[2]:
            result.append(('E_RECV_CB', x))
        w = west[x]
        # A west send starts once x+1 has committed its owned final result.
        if nodes[x + 1][3] and nodes[x][2] and not w[0]:
            result.append(('W_TRANSFER', x))
        if w[0] and not w[1]:
            result.append(('W_SEND_CB', x))
        if w[0] and not w[2]:
            result.append(('W_RECV_CB', x))
    return result


def step(state, event, unsafe=False):
    if event not in events(state):
        raise AssertionError('Disabled event')
    nodes = [list(v) for v in state[0]]
    east = [list(v) for v in state[1]]
    west = [list(v) for v in state[2]]
    kind, x = event
    if kind == 'E_TRANSFER':
        east[x][0] = True
    elif kind == 'E_SEND_CB':
        east[x][1] = True
        nodes[x][1] = True
        nodes[x][2] = True
    elif kind == 'E_RECV_CB':
        east[x][2] = True
        if nodes[x + 1][0]:
            raise AssertionError('Duplicate local compute')
        nodes[x + 1][0] = True
        if x + 1 == len(nodes) - 1:
            nodes[x + 1][3] = True
        elif unsafe:
            nodes[x + 1][2] = True
    elif kind == 'W_TRANSFER':
        # DMA writes the same packet storage; the lease applies at transfer,
        # not merely when the receive callback later reads it.
        if not nodes[x][1]:
            raise AssertionError('Buffer reused before east-send callback')
        west[x][0] = True
    elif kind == 'W_SEND_CB':
        west[x][1] = True
        nodes[x + 1][4] = True
    elif kind == 'W_RECV_CB':
        west[x][2] = True
        if nodes[x][3]:
            raise AssertionError('Duplicate output commit')
        nodes[x][3] = True
        if x == 0:
            nodes[x][4] = True
    return tuple(map(tuple, nodes)), tuple(map(tuple, east)), tuple(map(tuple, west))


def complete(state):
    nodes, east, west = state
    return (all(v[0] and v[3] and v[4] for v in nodes)
            and all(all(v) for v in east + west))


def explore(n, max_states=200000):
    pending = [initial(n)]
    seen = set(pending)
    terminals = 0
    while pending:
        state = pending.pop()
        enabled = events(state)
        if not enabled:
            if not complete(state):
                raise AssertionError('Protocol deadlock')
            terminals += 1
        for event in enabled:
            child = step(state, event)
            if child not in seen:
                seen.add(child)
                pending.append(child)
                if len(seen) > max_states:
                    raise AssertionError('Model exploration bound')
    return len(seen), terminals


class ProtocolTests(unittest.TestCase):
    def test_exhaustive_small_chains(self):
        for n in (2, 3, 4, 8):
            count, terminals = explore(n)
            self.assertGreater(count, n)
            self.assertEqual(terminals, 1)
            print('exhaustive', n, 'nodes', count, 'states', terminals, 'terminal')

    def test_seeded_eight_node_interleavings(self):
        for seed in range(256):
            rng = random.Random(seed)
            state = initial(8)
            count = 0
            while events(state):
                state = step(state, rng.choice(events(state)))
                count += 1
                self.assertLessEqual(count, 42)
            self.assertTrue(complete(state))
            self.assertEqual(count, 42)
        print('256 seeded eight-node interleavings passed')

    def test_early_west_arm_is_unsafe(self):
        # The last PE can return before its predecessor's send callback runs.
        state = initial(2, unsafe=True)
        state = step(state, ('E_TRANSFER', 0), unsafe=True)
        state = step(state, ('E_RECV_CB', 0), unsafe=True)
        with self.assertRaisesRegex(AssertionError, 'Buffer reused'):
            step(state, ('W_TRANSFER', 0), unsafe=True)

    def test_physical_transfer_does_not_release_sender(self):
        state = step(initial(2), ('E_TRANSFER', 0))
        self.assertFalse(state[0][0][1])
        self.assertFalse(state[0][0][2])
        state = step(state, ('E_RECV_CB', 0))
        self.assertNotIn(('W_TRANSFER', 0), events(state))
        state = step(state, ('E_SEND_CB', 0))
        self.assertIn(('W_TRANSFER', 0), events(state))


if __name__ == '__main__':
    unittest.main(verbosity=2)
