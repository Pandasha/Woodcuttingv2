# Panda-Woodcutting-v2Python

Cut trees at a chosen grove with wood box support and local banking.

**[Download woodcutting.py](woodcutting.py?raw=true)** · BotWithUs V2 · Windows · v1.2

> [!IMPORTANT]
> **A task list takes priority over manual actions.** Leave it empty for manual mode. When the list finishes, the script stops. It won’t start the highlighted manual method.

## Install

1. Download the Python file above. If the browser displays code, use **Ctrl+S** and save it as `woodcutting.py`.
2. Press **Win+R**, paste `%USERPROFILE%\.botwithus\scripts\python` and press **Enter**.
3. Copy the file into that folder. Check that the filename ends in `.py`.
4. Launch **Panda-Woodcutting-v2Python** from the BotWithUs V2 script list. The window opens paused.

## Quick start · manual mode

1. Bring a hatchet equipped or on your tool belt. Leave free backpack space and enable navigation.
2. Open a nearby bank, press **Mark bank** and wait for **Bank marked**. Close the bank.
3. Walk up to the tree, choose a method with **Previous** or **Next**, select its row and press **Start**.

In manual mode the spot where you press Start becomes the return point. Choose a bank on the same floor with a clear walking route, ideally close by. The script walks both ways and stops if navigation fails. It uses a full bank with a **Bank** option. Deposit boxes and teleport routes aren't supported.

**Action bar** · No bindings required. Your bank and work locations last for this session only. If you skip marking the bank, the script pauses when it needs one.

## Optional task list

Use **−10 / −1 / +1 / +10** to set a target of matching resources (Woodcutting XP for choking ivy). Mark the bank first, close it, then stand at the work spot before adding the row. Each row remembers **its own work spot and bank**. To change banks for another row, open the new bank and press **Re-mark bank** before adding it.

The task counts matching gains observed in your backpack. Existing items do not count as new gains, but matching items may still be deposited. Avoid moving items or using automatic item transfers during a run. A final action can yield more than the target. Each row includes a final trip to the bank, even for a partly filled backpack.

### Which bank?

The script walks to the tile recorded by **Mark bank** and opens a nearby full bank. Check the coordinates in the window or on each task row. Pick a clear walking route on the same floor, within 250 tiles. A task list needs a bank marker. Manual mode can start without one and will pause when it needs a bank.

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
