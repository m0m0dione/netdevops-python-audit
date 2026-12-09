import json
import os
from datetime import datetime
import yaml
from netmiko import ConnectHandler
from rich.console import Console
from rich.table import Table

console = Console()


def extract_ospf_neighbors(data):
    """Parcourt le JSON FRRouting pour extraire tous les voisins OSPF."""
    neighbors = []
    if isinstance(data, dict):
        for key, val in data.items():
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, dict) and ("nbrState" in item or "state" in item):
                        state = item.get("nbrState") or item.get("state", "Unknown")
                        neighbors.append({
                            "neighbor_id": key,
                            "state": state,
                            "interface": item.get("ifaceName", "N/A"),
                            "address": item.get("ifaceAddress", "N/A"),
                        })
            else:
                neighbors.extend(extract_ospf_neighbors(val))
    return neighbors


def main():
    with open("inventory.yml", "r", encoding="utf-8") as f:
        inventory = yaml.safe_load(f)

    ssh_key = os.path.expanduser(inventory["defaults"]["key_file"])
    expected_loopbacks = [f"{r['router_id']}/32" for r in inventory["routers"]]

    audit_results = []
    global_ok = True

    table = Table(title="Rapport d'Audit Réseau OSPF — NetDevOps Lab")
    table.add_column("Routeur", style="bold cyan")
    table.add_column("Router-ID", style="white")
    table.add_column("Voisins Full", justify="center")
    table.add_column("Détail Voisins", style="dim")
    table.add_column("Routes Loopback", justify="center")
    table.add_column("Statut", justify="center")

    for router in inventory["routers"]:
        device = {
            "device_type": inventory["defaults"]["device_type"],
            "host": router["host"],
            "username": inventory["defaults"]["username"],
            "use_keys": True,
            "key_file": ssh_key,
        }

        try:
            with ConnectHandler(**device) as conn:
                nbr_raw = conn.send_command('vtysh -c "show ip ospf neighbor json"')
                route_raw = conn.send_command('vtysh -c "show ip route json"')

            nbr_json = json.loads(nbr_raw)
            route_json = json.loads(route_raw)

            neighbors = extract_ospf_neighbors(nbr_json)
            full_neighbors = [n for n in neighbors if "Full" in n["state"]]
            missing_routes = [pfx for pfx in expected_loopbacks if pfx not in route_json]

            nbr_ok = len(full_neighbors) == router["expected_neighbors"]
            routes_ok = len(missing_routes) == 0
            router_ok = nbr_ok and routes_ok

            if not router_ok:
                global_ok = False

            nbr_summary = ", ".join(
                f"{n['neighbor_id']} ({n['state']})" for n in neighbors
            ) or "Aucun"

            table.add_row(
                router["name"],
                router["router_id"],
                f"{len(full_neighbors)}/{router['expected_neighbors']}",
                nbr_summary,
                "3/3 OK" if routes_ok else f"Manquant: {', '.join(missing_routes)}",
                "[bold green]CONFORME[/bold green]" if router_ok else "[bold red]ANOMALIE[/bold red]",
            )

            audit_results.append({
                "router": router["name"],
                "host": router["host"],
                "router_id": router["router_id"],
                "compliant": router_ok,
                "expected_neighbors": router["expected_neighbors"],
                "full_neighbors_count": len(full_neighbors),
                "neighbors": neighbors,
                "missing_loopback_routes": missing_routes,
            })

        except Exception as e:
            global_ok = False
            table.add_row(router["name"], router["router_id"], "-", str(e), "-", "[bold red]ERREUR SSH[/bold red]")
            audit_results.append({
                "router": router["name"],
                "compliant": False,
                "error": str(e),
            })

    console.print()
    console.print(table)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = f"reports/audit_ospf_{timestamp}.json"
    with open(report_path, "w", encoding="utf-8") as out:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "global_compliant": global_ok,
            "results": audit_results,
        }, out, indent=2)

    console.print(f"\n[bold]Rapport JSON exporté :[/bold] {report_path}\n")


if __name__ == "__main__":
    main()
