import os
import osmnx as ox
import networkx as nx
import numpy as np
from shapely.geometry import Point
import gpxpy, gpxpy.gpx


# Home configurations

HOME_LAT, HOME_LON = 44.5983,-72.9977    #home coordinates
R_KM = 15                               #Radius from home in kilometers
TARGET_DISTANCE = 60                    #Target distance of loop
TARGET_ELEVATION = 0                    #Target route elevation gain


ox.settings.use_cache = True           # speed up repeats (or False to disable)
ox.settings.cache_folder = "ox_cache"  # keep it contained in your project
ox.settings.timeout = 180

# Saved graph filename – includes home + radius so changing them makes a new file
GRAPH_PATH = f"graph_{HOME_LAT:.4f}_{HOME_LON:.4f}_{R_KM}km.graphml"


"""
This function will generate G, a weighted, directed graph of all bike-suitable routes
within a circle defined around your home coordinates defined by the radius you set.
"""
def build_graph():
    print("Downloading OSM bike network…")
    G = ox.graph_from_point(
        (HOME_LAT, HOME_LON),       #center coordinate around home
        dist=R_KM * 1000 * 1.3,     #radius of search area in meters
        network_type="bike",        #selects route specific for bikes
        simplify=True,              #simplifies graph topology - merges chains of nodes along straight path
    )
    return G


def keep_largest_component(G, strongly=False):
    """
    Return the largest connected component of G.
    Use weak connectivity for routing graphs (default), or strong if you really want.
    """
    comps = nx.strongly_connected_components(G) if strongly else nx.weakly_connected_components(G)
    largest = max(comps, key=len)
    return G.subgraph(largest).copy()


"""
Option to load a graph that you've already built instead of building a new one in the terminal
each time you run the program
"""
def load_or_build_graph():
    if os.path.exists(GRAPH_PATH):
        print(f"Loading saved graph from {GRAPH_PATH} …")
        return ox.load_graphml(GRAPH_PATH)

    # Build fresh
    G = build_graph()

    # Keep largest connected component (helps routing)
    G = keep_largest_component(G, strongly=False)

    # Clip to your exact radius if the function exists (OSMnx v1 vs v2 have different paths)
    try:
        # OSMnx 2.x
        from osmnx.graph.truncate import truncate_graph_dist as _truncate
        G = _truncate(G, (HOME_LAT, HOME_LON), max_dist=R_KM*1000, retain_all=False)
    except Exception:
        try:
            # OSMnx 1.x
            from osmnx.truncate import truncate_graph_dist as _truncate
            G = _truncate(G, (HOME_LAT, HOME_LON), max_dist=R_KM*1000, retain_all=False)
        except Exception:
            # If neither import works, just skip truncation (your 1.3× buffer is fine)
            pass

    ox.save_graphml(G, GRAPH_PATH)
    print(f"Graph saved to {GRAPH_PATH}")
    return G

"""
Find the node in graph G that is closest to home coordinates
"""
def nearest_home_node(G):
    #return home ID in G that is closest to (HOME_LON, HOME_LAT) - lon before lat due to osmnx specifications
    return ox.distance.nearest_nodes(G, HOME_LON, HOME_LAT)



def summarize_graph(G, label="graph"):
    print(f"[{label}] nodes={len(G.nodes):,}, edges={len(G.edges):,}")
    # Peek a node
    n0 = next(iter(G.nodes))
    print("  sample node:", n0, {k: G.nodes[n0][k] for k in ("y","x","street_count") if k in G.nodes[n0]})
    # Peek an edge (handles multiedges)
    u, v, k = next(iter(G.edges(keys=True)))
    print("  sample edge:", (u, v, k), {k2: G.get_edge_data(u, v)[k].get(k2) for k2 in ("length","highway","name","oneway")})


# ------------- MAIN -------------
def main():
    G = load_or_build_graph()
    
    S = summarize_graph(G, label="my_bike_network")

    home = nearest_home_node(G)
    print("home node id:", home)
    print("home node coords:", G.nodes[home]["y"], G.nodes[home]["x"])  # (lat, lon)

if __name__ == "__main__":
    main()