import os
import yaml
from netmiko import ConnectHandler
from rich.console import Console

console = Console()

with open("inventory.yml", "r", encoding="utf-8") as f:
    data = yaml.safe_load(f)

ssh_key = os.path.expanduser(data["defaults"]["key_file"])

for router in data["routers"]:
    console.print(f"\n[bold cyan]Connexion à {router['name']} ({router['host']})...[/bold cyan]")
    device = {
        "device_type": data["defaults"]["device_type"],
        "host": router["host"],
        "username": data["defaults"]["username"],
        "use_keys": True,
        "key_file": ssh_key,
    }
    try:
        with ConnectHandler(**device) as conn:
            output = conn.send_command('vtysh -c "show ip ospf neighbor"')
            console.print(f"[green]Connecté avec succès à {router['name']}[/green]")
            console.print(output)
    except Exception as e:
        console.print(f"[bold red]Erreur sur {router['name']} : {e}[/bold red]")
