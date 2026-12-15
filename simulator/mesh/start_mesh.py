"""Reproducible four-node scenario for the pinned H02 simulator."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from start import prepare
from generator import sensor_generator as sg


def load_nodes():
    nodes = json.loads((HERE / "nodes.json").read_text(encoding="utf-8-sig"))
    if len(nodes) != 4:
        raise ValueError("Expected three rooms and one gateway")
    for i, node in enumerate(nodes):
        room = f"raum-{i+1}" if i < 3 else None
        if (node["index"], node["nodeId"], node["role"], node["roomId"]) != (
            i, sg.meshtasticator_node_id(i), "room" if room else "gateway", room
        ):
            raise ValueError(f"Invalid mapping for node {i}")
    return nodes


def scenario(nodes, conf, distance=None):
    config = {}
    for n in nodes:
        i = n["index"]
        x = n["x"]
        if distance and i in (2, 3):
            x = (-1 if i == 2 else 1) * distance
        config[i] = dict(x=x, y=distance * 1.2 if distance and i == 0 else n["y"], z=conf.HM, isRouter=False,
                         isRepeater=False, isClientMute=False,
                         hopLimit=3, antennaGain=conf.GL, neighborInfo=False)
    return config


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--relay", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    nodes = load_nodes()
    prepare()
    import yaml
    from lib import interactive, phy

    distance = float(phy.MAXRANGE * 0.7) if args.relay else None
    config = scenario(nodes, interactive.conf, distance)
    for n in nodes:
        print(n["index"], n["nodeId"], n["roomId"] or "Gateway", config[n["index"]]["x"])
    options = argparse.Namespace(script=False, docker=True, forward=False,
                                 collisions=False, from_file=True, verbose=False)
    # Meshtasticator reads out/nodeConfig.yaml relative to its working directory.
    with tempfile.TemporaryDirectory() as work:
        previous = Path.cwd()
        try:
            os.chdir(work)
            Path("out").mkdir()
            Path("out/nodeConfig.yaml").write_text(yaml.safe_dump(config), encoding="utf8")
            sim = interactive.InteractiveSim(options)
            if args.check:
                try:
                    from check_mesh import check
                    check(sim, nodes, sg, args.relay)
                finally:
                    sim.close_nodes()
            else:
                interactive.CommandProcessor().cmdloop(sim)
        finally:
            os.chdir(previous)


if __name__ == "__main__":
    main()
