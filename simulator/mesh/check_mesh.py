"""Verify delivery on the destination TCP interface, including one H05 round."""
import random
from queue import Empty, Queue
import time

from radio import encode, decode


def check(sim, nodes, generator, relay):
    from pubsub import pub

    inbox = Queue()

    def receive(interface, packet):
        inbox.put((interface, packet))

    pub.subscribe(receive, "meshtastic.receive.text")
    try:
        for i, n in enumerate(sim.nodes):
            actual = n.iface.myInfo.my_node_num
            if f"!{actual:08x}" != nodes[i]["nodeId"]:
                raise RuntimeError(f"Unexpected firmware ID on node {i}")
        if relay:
            direct, *_ = sim.calc_receivers(sim.nodes[2], [sim.nodes[3]])
            if direct:
                raise RuntimeError("Direct link still possible")
        print("Waiting for node discovery...", flush=True)
        time.sleep(45)
        rooms = generator.create_nodes([n["roomId"] for n in nodes[:3]])
        rng = random.Random(39)
        for i in ([2] if relay else [0, 1, 2]):
            measurement = rooms[i].step(rng)
            for src, dst, text in [(i, 3, encode(measurement)), (3, i, f"H03-reply-{i}")]:
                packet = deliver(sim, inbox, src, dst, text)
                if dst == 3 and decode(packet["decoded"]["text"], nodes[i], generator) != measurement:
                    raise RuntimeError("H05 round trip failed")
                if relay:
                    route = [p.transmitter.nodeid for p in sim.graph.packets
                             if p.packet["id"] == packet["id"]]
                    print("Transmitters:", route)
                    if 1 not in route:
                        raise RuntimeError("Missing retransmission by node 1")
                time.sleep(3)
    finally:
        pub.unsubscribe(receive, "meshtastic.receive.text")


def deliver(sim, inbox, src, dst, text):
    sender, target = sim.nodes[src], sim.nodes[dst]
    sent = sender.iface.sendText(text, destinationId=target.hwId, wantAck=True)
    deadline = time.monotonic() + 60
    while True:
        try:
            interface, packet = inbox.get(timeout=max(0, deadline - time.monotonic()))
        except Empty:
            raise TimeoutError(f"No matching reception {src} -> {dst}") from None
        if (interface is target.iface and packet.get("from") == sender.hwId
                and packet.get("to") == target.hwId and packet.get("id") == sent.id
                and packet["decoded"].get("text") == text):
            print(f"RX {src} -> {dst} id={sent.id} {text}", flush=True)
            return packet
