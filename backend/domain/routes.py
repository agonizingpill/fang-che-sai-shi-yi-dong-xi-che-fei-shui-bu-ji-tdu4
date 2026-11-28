from domain.wash_bays_api import router as wash_bays
from domain.water_checks_api import router as water_checks
from domain.overflow_cards_api import router as overflow_cards
from domain.water_handoffs_api import router as water_handoffs

routers = (wash_bays, water_checks, overflow_cards, water_handoffs,)
