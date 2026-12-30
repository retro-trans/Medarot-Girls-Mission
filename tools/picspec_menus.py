"""picspec_menus.py - menu labels and messages."""
from picspec import seg, box, grid

# ---- buttons and short labels ------------------------------------------------------------------------------
_MID = dict(align='c', grow=9)
seg('CommonL_Letter_Button', ['Back', 'Setup', 'Medalia', 'Presets', 'End', 'Switch', 'OK', 'Buddies', 'Details', 'Medal Name', 'Remove',
     'Record', 'Register', 'Load', 'Tactics', 'Test Battle', 'Team Color', 'Favorite', 'Action', 'Listen', 'Spin', 'Medachange', 'Hint', 'Sort', 'OK',
     'Yes', 'No', 'Sortie', 'Buy Add-Ons', 'Voice', 'Retire'], 8, 0, align='l',
     opts={i: _MID for i in (6, 8, 11, 12, 14, 23, 24, 25)})
grid('ModSel_L_ListText1', 24, ['Story', 'Multiplayer', 'Add-On Content', 'Gallery'] * 2, 1, fnt='ital')
seg('ModSel_L_ListText2', ['Continue', 'Other Medarotter', 'Delete Save Data'], 10, 1, fnt='ital')
seg('ModSel_L_ListText3', ['This will delete your save data.\nIs that OK?', 'Deleted data cannot be restored.\nAre you really sure?'], 10, 5)
seg('ModSel_L_BtnNum', ['Close'])
seg('ChrSel_L_Dia', ['Continue', 'Continue', 'Other Medarotter', 'Other Medarotter', 'Delete Save Data', 'Delete Save Data',
     'This will delete your save data.\nIs that OK?', 'Deleted data cannot be restored.\nAre you really sure?'], 10, 0, region=(284, 0, 512, 240))
seg('CommonL_YNWord', ['OK', 'Close'])
seg('SaveL_ListText', ['Story', 'Multiplayer', 'AR Card'], 10)
seg('MissionL_Button', ['Challenge Missions', 'Medal Point Missions', 'Robattle Tower', 'Training Missions'], 10, fnt='ital')
seg('ShopL_ListText', ['Buy Parts', 'Buy Medalia', 'Medagacha', 'Sell Parts'], 10, fnt='ital')
seg('BuddyL_SwitchLeller', ['Buddy List', 'Co-op Robattle'], 10, fnt='ital')
seg('INRobottleL_Button', ['Check Opponents', 'Select Medarot', 'Select Buddy', 'Robattle, Fight!', 'Select Field', 'Setup', 'Please select a field',
     'Find an Opponent', None], 10, fnt='ital')
grid('INRobottleL_MedaSelect', 16, ['Choose a Medarot to set up', 'Choose a Medarot to send out'])
grid('INRobottleL_MedaCkTXT', 16, ['Leader', 'Buddy'])
grid('MrotchL_IconName', 16, ['Setup', 'Missions', 'Mail', 'Meda-Album', 'My Data', 'Shop', 'Next Robattle', 'Medal Boost', 'Buddies', 'To Title'])
seg('MissionL_TABFont', ['Main', 'Research'])
seg('ShopL_ButtonName', ['Buy', 'Back', 'Trade'])
seg('ShopL_ButtonName1', ['Yes', 'No', 'Sell', 'Cancel', 'Back'])
grid('MyDataL_TextL', 16, ['Hard', 'Normal', 'Easy', 'Normal', 'Simple', 'Graphics List'], fnt='ital')

# ---- messages ----------------------------------------------------------------------------------------------
seg('ShopL_SaleText', ['Sell one for 100 G?', 'Really sell this?', 'You have no Parts\nthat can be sold.'], 12, 3)
grid('ShopL_NotBuy', 16, ['Not enough G', 'Not enough badges'])
box('ShopL_SoldOut', [(27, 0, 215, 17, 'No Parts available to buy', dict(room=(27, 2, 215, 14))), (15, 16, 228, 32, 'No presents available to trade', dict(room=(15, 18, 228, 30)))], erase='row')
seg('MissionL_Dig_Text1', ['Medarotters left to play:', '', 'Choose the next', 'Medarotter.', 'There are no Medarotters', 'left to play.', 'The Medarot Tower mission',
     'will now end.', 'You do not have enough', 'Money Points to play.', 'Money Points needed', None], 24, 1)
seg('MissionL_Dig_Text2', ['Leave the medal mission?', 'You will earn only half the Medal Points.', None, None], 16, 1)
seg('MissionL_Dig_Text3', ['Leave', 'Stay', 'Back to mission menu'], 10)
seg('DLCL_LoadTEXT', ['Loading add-on content', 'Connecting to access point', 'Deleting content'], 10)
