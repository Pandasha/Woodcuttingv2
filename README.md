# Panda-Woodcutting-v2Python

**[Illustrated Woodcutting guide](Panda-Woodcutting-v1.4.pdf)** · PDF · 12 pages · v1.4

Cut trees at a chosen grove with wood box support and selectable banking.

**[Download woodcutting.py](woodcutting.py?raw=true)** · BotWithUs V2 · Windows · v1.4

> [!IMPORTANT]
> **A task list takes priority over manual actions.** Leave it empty for manual mode. When the list finishes, the script stops. It won’t start the highlighted manual method.

## Install

1. Download the Python file above. If the browser displays code, use **Ctrl+S** and save it as `woodcutting.py`.
2. Press **Win+R**, paste `%USERPROFILE%\.botwithus\scripts\python` and press **Enter**.
3. Copy the file into that folder. Check that the filename ends in `.py`.
4. Launch **Panda-Woodcutting-v2Python** from the BotWithUs V2 script list. The window opens paused.

## Quick start · manual mode

1. Bring a hatchet equipped or on your tool belt. Leave free backpack space and enable navigation.
2. Select **Bank route**. For **Mark Bank**, open a nearby bank, press **Mark bank**, wait for **Bank marked**, then close it.
3. Walk up to the tree, choose a method with **Previous** or **Next**, select its row and press **Start**.

In manual mode the spot where you press **Start** becomes the return point. Bank and work locations last for this session only.

## Optional task list

Use **−10 / −1 / +1 / +10** to set a target of matching resources (Woodcutting XP for choking ivy). Choose the bank route and stand at the work spot before adding the row. Each row remembers **its own work spot and bank**.

The task counts matching gains observed in your backpack. Existing items do not count as new gains, but matching items may still be deposited. Avoid moving items or using automatic item transfers during a run. A final action can yield more than the target. Each row includes a final trip to the bank, even for a partly filled backpack.

### Which bank?

For **Mark Bank**, save the marker before adding a banking task. Manual mode pauses when it needs a missing marker.

Select **Bank route** before **Start** or **Add task**. Each task remembers its own selection. The default is **Mark Bank**.

| Route | Setup |
| --- | --- |
| Mark Bank | Open a nearby full bank, click **Mark bank**, then close it. Choose a clear walk on the same floor within 250 tiles. |
| War's Retreat | Unlock War's Retreat Teleport and place it on a visible action bar. |
| House Teleport | Put House Teleport on a visible action bar. The script uses **Outside**. Your portal needs a nearby full bank. |
| Archaeology Journal Teleport | Put the journal on a visible action bar and **carry it in your backpack or equip it**. If the button cannot be identified, use the active main bar. |
| Burthorpe Lodestone Teleport | Unlock the Burthorpe lodestone. No action bar required. |

The script looks for a full bank after landing. It skips deposit boxes. Enable navigation for the return trip. Remote returns can use unlocked lodestones and walking. Some islands, instances and restricted areas need manual travel. Use a local bank there. If a trip pauses, check your location, supplies and the message before pressing **Resume**.

### Wood boxes

Carry a **wood box** that accepts the selected logs before starting. Bring one that supports every log type in your list. The cutter checks the backpack at the start of each row. It does not withdraw a box or require an action-bar slot.

When the backpack fills, it tries **Fill**. At the bank it empties stored logs and deposits matching loose logs. Without a box the cutter uses backpack space. A full or incompatible box may leave logs loose. Choking ivy, hollow trees, petrified roots and both bamboo methods skip the box.

### Build and run a list

1. Choose a method and target, then press **Add task**. Repeat for up to 25 tasks.
2. Open **Tasks** to review the order. Select a row and use **Up**, **Down** or **Remove**. Use **Methods** to add more.
3. Press **Start list**. The first row runs even if you last selected a different manual method.
4. Use **Pause** and **Resume list** to keep your place. If setup or a transfer needs attention, check the message before resuming. A blocked task stays first.
5. To abandon a list, pause, open **Tasks**, then press **Clear list** and **Confirm clear**. This returns you to manual mode without starting it.

Edit the order before starting. A running or paused list is locked. Lists last for the current script session only. Closing the window clears the list.

## How woodcutting works

Start within 18 tiles of the trees you want. The cutter searches this area for matching trees and waits up to 90 seconds for regrowth. For longer regrowth times, check the grove before pressing **Resume**.

Bring a compatible wood box in your backpack to use **Fill**. The script checks the bank for the returned logs after emptying the box. It also banks matching loose logs, special teak or mahogany logs and bird nests. Ivy gives XP without ordinary logs. Site access and any special tools are still required.

## Locations

1. Choose **Location** to filter the method list. **Current spot · all methods** keeps the full list available.
2. Stand beside your chosen resource. Select the method and bank route, then press **Start** or **Add task**. Each task records the location, your exact tile and the bank route.
3. For a location with a distance check, start within 60 tiles of its reference point on the same floor. For **On site**, check the area yourself. The script looks for matching nearby resources. Selecting a location does not travel there or unlock access.

| Location | Methods | Start check |
| --- | --- | --- |
| Draynor Village | Tree, Oak, Willow | 60 tiles |
| Lumbridge | Tree, Oak, Willow, Yew | 60 tiles |
| Seers' Village | Tree, Oak, Willow, Maple, Yew | 60 tiles |
| Catherby | Tree, Oak, Willow, Yew | 60 tiles |
| Karamja | Teak, Mahogany | 60 tiles |
| Menaphos Imperial District | Acadia | 60 tiles |
| Daemonheim Island (30 Dung) | Willow, Maple | 60 tiles |
| South of Cairn Isle | Mahogany | 60 tiles |
| Crwys (Plague's End) | Magic | 60 tiles |
| Dalia's nursery (grown) | Eternal magic | 60 tiles |
| Ivy wall on site | Choking ivy | On site |
| Fenmoor on site | Petrified roots | On site |

## Methods

| Target | Woodcutting | Main drop |
| --- | ---: | --- |
| Tree | 1 | logs |
| Achey | 1 | achey tree logs, achey logs |
| Oak | 10 | oak logs |
| Willow | 20 | willow logs |
| Teak | 30 | teak logs |
| Maple | 40 | maple logs |
| Hollow | 45 | bark |
| Acadia | 50 | acadia logs |
| Arctic pine | 54 | arctic pine logs |
| Eucalyptus | 58 | eucalyptus logs |
| Mahogany | 60 | mahogany logs |
| Petrified roots | 65 | petrified roots |
| Choking ivy | 68 | XP only |
| Yew | 70 | yew logs |
| Blisterwood | 76 | blisterwood logs |
| Magic | 80 | magic logs |
| Cursed magic | 82 | cursed magic logs |
| Elder | 90 | elder logs |
| Bamboo | 90 | bamboo |
| Golden bamboo | 96 | golden bamboo |
| Eternal magic | 100 | eternal magic logs |

## Controls and troubleshooting

- **Pause** stops new actions. A game action already in progress may finish.
- **Resume** continues a manual run. **Resume list** continues the current task.
- **Check setup** means the script needs attention. Read the message, fix the issue in game and resume. See the script log for the full message.
- **XP/h** appears after 30 active seconds. Close the window to stop.

Tested offline with simulated game states. Supervise your first run and verify the result in game.
