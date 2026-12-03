"""Dimension-neutral published maritime and industrial scenery bindings."""
from functools import partial

from .architectural_landscape import Masonry
from .industrial_landscape import (
    IndustrialStyle, quay, warehouse_district, mill_town, factory_row,
    silo_yard, watermill_bank, loading_gantry, freight_shelter, pump_gallery,
)

# Geometry is independent of these palettes; new dimensions can rebind any
# family without reimplementing a roof, wheel, truss or machine casing.
HARBOR = IndustrialStyle(
    Masonry((159,153,136),(190,182,156),(108,117,115),(129,133,124),
            (85,102,107),(143,104,81),(107,81,65),(160,136,91)),
    (142,108,81),(184,147,111),(87,76,67),
    (101,122,121),(157,167,151),(71,91,94),(111,146,151),(188,159,96))
BRICK = IndustrialStyle(
    Masonry((163,119,103),(193,149,123),(110,95,92),(139,106,95),
            (86,104,113),(98,108,111),(121,91,71),(170,141,95)),
    (145,112,90),(185,151,115),(91,77,67),
    (111,128,131),(168,179,174),(75,90,97),(113,143,150),(180,148,94))
STEEL = IndustrialStyle(
    Masonry((143,148,148),(180,182,173),(93,106,114),(118,129,132),
            (74,94,106),(94,113,124),(126,104,80),(177,151,99)),
    (138,112,89),(183,153,115),(91,82,73),
    (119,140,147),(185,194,187),(70,89,104),(106,144,164),(198,156,81))

maritime_warehouse_roofs = partial(warehouse_district,p=HARBOR,timber=True,distant=True)
maritime_granite_quay = partial(quay,p=HARBOR,wood=False)
maritime_timber_pier = partial(quay,p=HARBOR,wood=True)
maritime_warehouse_fronts = partial(warehouse_district,p=HARBOR,timber=True)
industry_brick_mill_skyline = partial(mill_town,p=BRICK)
industry_sawtooth_skyline = partial(factory_row,p=BRICK,distant=True)
industry_bulk_silos = partial(silo_yard,p=STEEL)
industry_brick_warehouse_fronts = partial(warehouse_district,p=BRICK,timber=False)
industry_watermill_bank = partial(watermill_bank,p=HARBOR)
industry_sawtooth_works = partial(factory_row,p=BRICK)
industry_loading_gantry = partial(loading_gantry,p=STEEL)
industry_freight_shelter = partial(freight_shelter,p=HARBOR)
industry_pump_gallery = partial(pump_gallery,p=STEEL)
