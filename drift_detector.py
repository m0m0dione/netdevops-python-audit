import difflib
import os
import yaml
from netmiko import ConnectHandler
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


def normalize_config(raw_text):
    """Nettoie les en-têtes dynamiques FRR pour une comparaison fiable."""
    ignored_prefixes = ("Building configuration", "Current configuration")
    lines = []
    for line in raw_text.splitlines():
        clean = line.rstrip()
        if not clean or clean.startswith(ignored_prefixes):
            continue
        lines.append(clean)
    return lines


def format_diff(diff_lines):
    """Colorise les ajouts (+) et suppressions (-) pour l'affichage terminal."""
    styled = []
    for line in diff_lines:
        if line.startswith("+++") or line.startswith("---"):
            styled.append(f"[bold]{line}[/bold]")
        elif line.startswith("+"):
            styled.append(f"[bold green]{line}[/bold green]")
        elif line.startswith("-"):
            styled.append(f"[bold red]{line}[/bold red]")
        else:
            styled.append(f"[dim]{line}[/dim]")
    return "\n".join(styled)


def main():
    with open("inventory.yml", "r", encoding="utf-8") as f:
        inventory = yaml.safe_load(f)

    ssh_key = os.path.expanduser(inventory["defaults"]["key_file"])

    table = Table(title="Détection de Dérive de Configuration (Configuration Drift)")
    table.add_column("Routeur", style="bold cyan")
    table.add_column("Référence", style="white")
    table.add_column("Écarts détectés", justify="center")
    table.add_column("Statut", justify="center")

    drifts_found = {}

    for router in inventory["routers"]:
        name = router["name"]
        golden_path = f"golden_configs/{name}.conf"

        with open(golden_path, "r", encoding="utf-8") as gf:
            golden_lines = normalize_config(gf.read())

        device = {
            "device_type": inventory["defaults"]["device_type"],
            "host": router["host"],
            "username": inventory["defaults"]["username"],
            "use_keys": True,
            "key_file": ssh_key,
        }

        with ConnectHandler(**device) as conn:
            live_raw = conn.send_command('vtysh -c "show running-config"')

        live_lines = normalize_config(live_raw)

        diff = list(difflib.unified_diff(
            golden_lines,
            live_lines,
            fromfile=f"golden/{name}.conf (Référence Git)",
            tofile=f"live/{name} (Running-Config)",
            lineterm="",
        ))

        if not diff:
            table.add_row(name, golden_path, "0", "[bold green]CONFORME[/bold green]")
        else:
            changes = sum(1 for l in diff if (l.startswith("+") or l.startswith("-")) and not l.startswith(("+++", "---")))
            table.add_row(name, golden_path, str(changes), "[bold red]DÉRIVE DÉTECTÉE[/bold red]")
            drifts_found[name] = diff

    console.print()
    console.print(table)

    for name, diff in drifts_found.items():
        console.print()
        console.print(Panel(
            format_diff(diff),
            title=f"[bold red]Détail de la dérive sur {name}[/bold red]",
            border_style="red",
        ))


if __name__ == "__main__":
    main()
