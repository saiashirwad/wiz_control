import asyncio
import sys
import click
from rich.console import Console
from rich.table import Table

from .config import load_config, save_config, hex_to_rgb, CONFIG_FILE
from . import bulb

console = Console()


def run(coro):
    return asyncio.run(coro)


@click.group()
@click.version_option()
def main():
    pass


@main.command()
@click.option("--save", is_flag=True, help="Save discovered bulbs to config")
def discover(save):
    config = load_config()
    broadcast = config.get("broadcast", "192.168.0.255")
    
    console.print(f"[dim]Scanning {broadcast}...[/dim]")
    mac_to_ip = run(bulb.discover_bulbs(broadcast, passes=5))
    
    if not mac_to_ip:
        console.print("[red]No bulbs found[/red]")
        return
    
    table = Table(title=f"Found {len(mac_to_ip)} bulb(s)")
    table.add_column("MAC", style="cyan")
    table.add_column("IP", style="green")
    table.add_column("Status")
    
    for mac, ip in sorted(mac_to_ip.items()):
        state = run(bulb.get_bulb_state(ip))
        status = "[green]ON[/green]" if state and state["on"] else "[dim]OFF[/dim]"
        table.add_row(mac, ip, status)
    
    console.print(table)
    
    if save:
        existing = config.get("bulbs", {})
        for i, (mac, ip) in enumerate(mac_to_ip.items()):
            name = f"bulb{i + 1}"
            for n, info in existing.items():
                if info.get("mac") == mac:
                    name = n
                    break
            config.setdefault("bulbs", {})[name] = {"mac": mac, "ip": ip}
        save_config(config)
        console.print(f"[green]Saved to {CONFIG_FILE}[/green]")


@main.command("list")
def list_bulbs():
    config = load_config()
    bulbs = config.get("bulbs", {})
    
    if not bulbs:
        console.print("[yellow]No bulbs configured. Run 'wiz discover --save' first.[/yellow]")
        return
    
    table = Table(title="Configured Bulbs")
    table.add_column("Name", style="cyan")
    table.add_column("MAC", style="dim")
    table.add_column("IP", style="green")
    table.add_column("Status")
    
    for name, info in bulbs.items():
        state = run(bulb.get_bulb_state(info["ip"]))
        if state and state["on"]:
            status = "[green]ON[/green]"
            if state.get("brightness"):
                status += f" ({state['brightness']})"
        else:
            status = "[dim]OFF[/dim]"
        table.add_row(name, info["mac"], info["ip"], status)
    
    console.print(table)


@main.command()
@click.argument("name", required=False)
@click.option("-b", "--brightness", type=int, default=200, help="Brightness 0-255")
@click.option("-t", "--temp", type=int, help="Color temperature in Kelvin (2700-6500)")
@click.option("-a", "--all", "all_bulbs", is_flag=True, help="All bulbs")
def on(name, brightness, temp, all_bulbs):
    config = load_config()
    bulbs = config.get("bulbs", {})
    
    if all_bulbs:
        targets = [(n, info["ip"]) for n, info in bulbs.items()]
    elif name:
        if name not in bulbs:
            console.print(f"[red]Bulb '{name}' not found[/red]")
            return
        targets = [(name, bulbs[name]["ip"])]
    else:
        console.print("[red]Specify bulb name or use --all[/red]")
        return
    
    for n, ip in targets:
        run(bulb.turn_on(ip, brightness=brightness, temp=temp or 2700))
        console.print(f"[green]{n}[/green] ON")


@main.command()
@click.argument("name", required=False)
@click.option("-a", "--all", "all_bulbs", is_flag=True, help="All bulbs")
def off(name, all_bulbs):
    config = load_config()
    bulbs = config.get("bulbs", {})
    
    if all_bulbs:
        targets = [(n, info["ip"]) for n, info in bulbs.items()]
    elif name:
        if name not in bulbs:
            console.print(f"[red]Bulb '{name}' not found[/red]")
            return
        targets = [(name, bulbs[name]["ip"])]
    else:
        console.print("[red]Specify bulb name or use --all[/red]")
        return
    
    for n, ip in targets:
        run(bulb.turn_off(ip))
        console.print(f"[dim]{n}[/dim] OFF")


@main.command()
@click.argument("name", required=False)
@click.argument("color")
@click.option("-b", "--brightness", type=int, default=255, help="Brightness 0-255")
@click.option("-a", "--all", "all_bulbs", is_flag=True, help="All bulbs")
def color(name, color, brightness, all_bulbs):
    config = load_config()
    bulbs_cfg = config.get("bulbs", {})
    
    if color.startswith("#"):
        rgb = hex_to_rgb(color)
    else:
        try:
            parts = color.split(",")
            rgb = (int(parts[0]), int(parts[1]), int(parts[2]))
        except (ValueError, IndexError):
            console.print(f"[red]Invalid color. Use hex (#ff0000) or r,g,b (255,0,0)[/red]")
            return
    
    if all_bulbs:
        targets = [(n, info["ip"]) for n, info in bulbs_cfg.items()]
    elif name:
        if name not in bulbs_cfg:
            console.print(f"[red]Bulb '{name}' not found[/red]")
            return
        targets = [(name, bulbs_cfg[name]["ip"])]
    else:
        console.print("[red]Specify bulb name or use --all[/red]")
        return
    
    for n, ip in targets:
        run(bulb.set_color(ip, rgb, brightness))
        console.print(f"[green]{n}[/green] set to {color}")


@main.command()
@click.argument("args", nargs=-1, required=True)
def mode(args):
    config = load_config()
    bulbs_cfg = config.get("bulbs", {})
    modes = config.get("modes", {})
    
    if len(args) == 1:
        mode_name = args[0]
        targets = [(n, info["ip"]) for n, info in bulbs_cfg.items()]
    elif len(args) == 2:
        name, mode_name = args[0], args[1]
        if name not in bulbs_cfg:
            console.print(f"[red]Bulb '{name}' not found[/red]")
            return
        targets = [(name, bulbs_cfg[name]["ip"])]
    else:
        console.print("[red]Usage: wiz mode <mode_name> OR wiz mode <bulb> <mode_name>[/red]")
        return
    
    if mode_name not in modes:
        console.print(f"[red]Mode '{mode_name}' not found. Available: {', '.join(modes.keys())}[/red]")
        return
    
    m = modes[mode_name]
    
    brightness = m.get("brightness", 200)
    
    if m.get("hex") == "random":
        console.print("[yellow]Party mode! Ctrl+C to stop[/yellow]")
        try:
            run(bulb.party_mode([ip for _, ip in targets]))
        except KeyboardInterrupt:
            console.print("\n[dim]Party stopped[/dim]")
        return
    
    for n, ip in targets:
        if "hex" in m:
            rgb = hex_to_rgb(m["hex"])
            run(bulb.set_color(ip, rgb, brightness))
        elif "temp" in m:
            run(bulb.turn_on(ip, brightness=brightness, temp=m["temp"]))
        console.print(f"[green]{n}[/green] set to {mode_name}")


@main.command()
def modes():
    config = load_config()
    modes_cfg = config.get("modes", {})
    
    table = Table(title="Available Modes")
    table.add_column("Name", style="cyan")
    table.add_column("Settings")
    
    for name, settings in modes_cfg.items():
        desc = ", ".join(f"{k}={v}" for k, v in settings.items())
        table.add_row(name, desc)
    
    console.print(table)


@main.command("add-mode")
@click.argument("name")
@click.option("--hex", "hex_color", help="Hex color (#ff0000)")
@click.option("--temp", type=int, help="Color temperature in Kelvin")
@click.option("-b", "--brightness", type=int, default=200, help="Brightness 0-255")
def add_mode(name, hex_color, temp, brightness):
    config = load_config()
    
    mode_cfg = {"brightness": brightness}
    if hex_color:
        mode_cfg["hex"] = hex_color
    elif temp:
        mode_cfg["temp"] = temp
    else:
        console.print("[red]Specify --hex or --temp[/red]")
        return
    
    config.setdefault("modes", {})[name] = mode_cfg
    save_config(config)
    console.print(f"[green]Mode '{name}' saved[/green]")


@main.command()
@click.argument("name")
@click.argument("new_name")
def rename(name, new_name):
    config = load_config()
    bulbs = config.get("bulbs", {})
    
    if name not in bulbs:
        console.print(f"[red]Bulb '{name}' not found[/red]")
        return
    
    bulbs[new_name] = bulbs.pop(name)
    save_config(config)
    console.print(f"[green]Renamed '{name}' to '{new_name}'[/green]")


@main.command()
def config():
    console.print(f"Config file: {CONFIG_FILE}")
    cfg = load_config()
    console.print_json(data=cfg)


if __name__ == "__main__":
    main()
