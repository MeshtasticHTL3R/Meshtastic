import random
from queue import Queue
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from check_mesh import deliver
from radio import encode, decode
from start_mesh import load_nodes, prepare, scenario, sg


def test_mapping():
    nodes = load_nodes()
    assert [n["roomId"] for n in nodes] == ["raum-1", "raum-2", "raum-3", None]
    assert nodes[-1]["role"] == "gateway"


@pytest.mark.parametrize("i", [0, 1, 2])
def test_radio(i):
    n = load_nodes()[i]
    m = sg.RoomNode(n["roomId"], n["nodeId"]).step(random.Random(39))
    packet = encode(m)
    assert len(packet.encode()) < 150
    assert decode(packet, n, sg) == m
    with pytest.raises(ValueError):
        decode(packet, load_nodes()[3], sg)


def test_destination_only():
    sim = Mock()
    sim.nodes = [SimpleNamespace(hwId=i+16, iface=Mock()) for i in range(4)]
    sim.nodes[0].iface.sendText.return_value.id = 42
    inbox = Queue()
    packet = {"from": 16, "to": 19, "id": 42, "decoded": {"text": "test"}}
    inbox.put((sim.nodes[0].iface, packet))
    inbox.put((sim.nodes[3].iface, dict(packet, id=43)))
    inbox.put((sim.nodes[3].iface, packet))
    assert deliver(sim, inbox, 0, 3, "test") is packet
    assert inbox.empty()


@pytest.mark.parametrize("relay", [False, True])
def test_radio_model(relay, monkeypatch):
    from start_mesh import HERE
    if not (HERE.parents[2] / "Meshtasticator/interactiveSim.py").exists():
        pytest.skip("Requires the H02 checkout")
    monkeypatch.chdir(HERE)
    prepare()
    from lib import interactive as lib, phy
    config = scenario(load_nodes(), lib.conf, float(phy.MAXRANGE * .7) if relay else None)
    nodes = []
    for i, n in config.items():
        nodes.append(lib.InteractiveNode(lib.conf, nodes, i, 16+i, 4403+i, n))
    for src in nodes:
        others = [n for n in nodes if n != src]
        rx, *_ = lib.InteractiveSim.calc_receivers(None, src, others)
        expected = others if not relay or src.nodeid == 1 else [nodes[1]]
        assert rx == expected
