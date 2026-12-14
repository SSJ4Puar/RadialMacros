Assisted by whatever AI is default with brave browser search
Use this at your own risk. I tested it and it works for me.
If you want to make improvements fork it and have at it.
- SSJ4Puar

# RadialMarcos
This project aims to allow you to customize your own Radial Menu system. 

It uses the XInput controller setup from the FFXI Controller
config. You'll want to use that configuration with this addon.

I've tested this with both a official 360 controller and a knock
off to some success. I don't use Playstation controllers but
I would imagine as long as XInput is serving the controller input
to the game it'll probably work.

This addon allows you to basically map commands you can type
into the FFXI text window to an input in the radial menu.

You have full access to all the windower command via the // command
indicator.

# configuration files
## slots.lua files
When you first load the addon it will load the default slots.lua file.</br>
It will attempt to load files in the following order:</br>
1. characterName_mainjob_slots.lua - Galkasbelonginthemines_WAR_slots.lua
2. mainjob_slots.lua - WAR_slots.lua
3. mainjob.lua - WAR.lua
4. slots.lua (catch all default)

It will load the 1st one it finds.</br>
The slots lua supports text and icons from the game</br>
```lua
return {
  { text="Cure", cmd="/ma 'Cure' <t>" },
  { icon=4096 , sub="fire.lua" },
  { img="stone.png", cmd="/ma 'Stone II' <t>" },
}
```
Display Options (mutually exclusive):</br>
text - Displays text in game for that option cannot be used with icon</br>
icon - Displays the visual for the item of that number (4096 = firecrystal)</br>
img - Displays a png or jpeg </br>

Action Options (mutually exclusive):<br/>
cmd - Executes the command specified when that option is selected</br>
sub - Loads a new radial menu of the specified lua</br>

## config.json file
There is a config.json file:</br>
```json
{
    "invert_ry": false
}
```
invert_ry: true|false  - inverts the y-axis

# Controls and use
left bumper (l1 for playstation) will open the menu</br>
right bumper (r1 for playstation) will bring you back to the previous radial menu

To execute a radial menu option hold down left bumper</br>
  This will cause the radial menu to show up </br>
When you select what you want let go of the left bumper</br>
The command should execute</br>
If you goto a new sub menu then you have to press left bumper and move again for it to change

# Dependencies
This project was built using the NUI plugin by jintawk</br>
you will need to build the nui DLL file</br>
Requires MinGW-w64 i686. From the addon root:</br>
    sh plugin/build.sh</br>
Output: libs/_RadialMacros.dll</br>
To update nui: clone https://github.com/jintawk/nui and copy src/* over plugin/nui/
