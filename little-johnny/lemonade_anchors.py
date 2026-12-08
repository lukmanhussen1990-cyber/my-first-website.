"""Project key objects of the Ep.3 lemonade-stand shot (ep3_price) to screen space for Ep.4 labels."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import shots_ep3, shots_ep4
from lib import reset
reset()
shots_ep3.ep3_price()
pts = shots_ep4.project({"LAND": "Stand_bowl", "LAND2": "Stand_pitcher", "LABOR": "Bob_head", "CAPITAL": "Stand_front",
                         "ENTREPRENEUR": "J_head"})
shots_ep4.save_data("ep4_lemonade", pts)
print(pts)
