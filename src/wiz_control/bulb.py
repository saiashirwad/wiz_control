import asyncio
import random
import warnings
from pywizlight import discovery, wizlight, PilotBuilder

warnings.filterwarnings("ignore", message=".*Event loop is closed.*")


async def discover_bulbs(broadcast: str, passes: int = 3) -> dict[str, str]:
    mac_to_ip = {}
    for _ in range(passes):
        bulbs = await discovery.discover_lights(broadcast_space=broadcast)
        for b in bulbs:
            mac_to_ip[b.mac] = b.ip
        await asyncio.sleep(0.3)
    return mac_to_ip


async def get_bulb_state(ip: str) -> dict | None:
    try:
        b = wizlight(ip)
        state = await b.updateState()
        return {
            "on": state.get_state(),
            "brightness": state.get_brightness(),
            "colortemp": state.get_colortemp(),
            "rgb": state.get_rgb(),
            "scene": state.get_scene(),
        }
    except Exception:
        return None


async def turn_on(ip: str, brightness: int = 200, temp: int | None = None, rgb: tuple | None = None):
    b = wizlight(ip)
    if rgb:
        await b.turn_on(PilotBuilder(rgb=rgb, brightness=brightness))
    elif temp:
        await b.turn_on(PilotBuilder(colortemp=temp, brightness=brightness))
    else:
        await b.turn_on(PilotBuilder(brightness=brightness))


async def turn_off(ip: str):
    b = wizlight(ip)
    await b.turn_off()


async def set_color(ip: str, rgb: tuple[int, int, int], brightness: int = 255):
    b = wizlight(ip)
    await b.turn_on(PilotBuilder(rgb=rgb, brightness=brightness))


async def party_mode(ips: list[str], interval: float = 0.5):
    bulbs = [wizlight(ip) for ip in ips]
    while True:
        for b in bulbs:
            rgb = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
            asyncio.create_task(b.turn_on(PilotBuilder(rgb=rgb, brightness=255)))
        await asyncio.sleep(interval)
