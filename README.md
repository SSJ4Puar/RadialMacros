# RadialMarcos
This project aims to allow you to customize your own
Radial Menu system. 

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
When you first load the addon it will load the default slots.lua file.
It will attempt to load files in the following order:
1. <character name>_<mainjob>_slots.lua
2. <mainjob>_slots.lua
3. <mainjob>.lua
4. slots.lua

It will load the 1st one it finds.
The slots lua supports text and icons from the game
return {
  { text="Cure", cmd="/ma 'Cure' <t>" },
  { icon=4096 , sub="fire.lua" },
}
text - Displays text in game for that option cannot be used with icon
icon - Displays the visual for the item of that number (4096 = firecrystal)
cmd - Executes the command specified when that option is selected
sub - Loads a new radial menu of the specified lua

## config.json file
There is a config.json file:
invert_ry: true|false  - inverts the y-axis

# Controls and use
left bumper (l1 for playstation) will open the menu when you move the right analog stick
right bumper (r1 for playstation) will bring you back to the top radial menu

To execute a radial menu option hold down left bumper
Drag the right analog stick in a direction 
  This will cause the radial menu to show up
When you select what you want let go of the left bumper
The command should execute
If you goto a new sub menu then you have to press left bumper and move again for it to change

# Dependencies
## This project was built using the NUI plugin by jintawk
## you will need to build the nui DLL file 
Requires MinGW-w64 i686. From the addon root:
    sh plugin/build.sh
Output: libs/_RadialMacros.dll
To update nui: clone https://github.com/jintawk/nui and copy src/* over plugin/nui/
