# Woodcutting

Cut trees at a chosen grove with wood box support and local banking.

**[Download woodcutting.py](woodcutting.py?raw=true)** · BotWithUs V2 · Windows · v1.0

## Install

1. Download the Python file above. If the browser displays code, use **Ctrl+S** and save it as `woodcutting.py`.
2. Press **Win+R**, paste `%USERPROFILE%\.botwithus\scripts\python` and press **Enter**.
3. Copy the file into that folder. Check that the filename ends in `.py`.
4. Launch **Woodcutting** from the BotWithUs V2 script list. The window opens paused.

## Quick start

1. Bring a hatchet equipped or on your tool belt. Leave free backpack space and enable navigation.
2. Open a nearby bank, press **Mark bank** and wait for **Bank marked**. Close the bank.
3. Walk up to the tree, choose a method with **Previous** or **Next**, select its row and press **Start**.

The spot where you press Start becomes the return point. Choose a bank on the same floor with a clear walking route, ideally close by. The script walks both ways and stops if navigation fails. It uses a full bank with a **Bank** option. Deposit boxes and teleport routes aren't supported.

**Action bar** · No bindings required. Your bank and work locations last for this session only. If you skip marking the bank, the script pauses when it needs one.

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
- **Resume** continues the selected method. Changing methods starts a fresh run.
- **Check setup** means the script needs attention. Read the message, fix the issue in game and resume. See the script log for the full message.
- **XP/h** appears after 30 active seconds. Close the window to stop.

Tested offline with simulated game states. Supervise your first run and verify the result in game.
