# Checks earth engines connection valid and initialize API
import ee

PROJECT = "project-wildfire-516715"
ee.Initialize(project=PROJECT)

i_date = "2017-01-01"
f_date = "2018-01-01"
# ERA5 Land: does 2017 have 365 days and the variables we need?
col = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR").filterDate(i_date, f_date)
print("ERA5Land days 2017:", col.size().getInfo())                      
first = col.first()
print("first date:", first.date().format("YYYY-MM-dd").getInfo())           # expect 2017-01-01
print("has soil moisture:", "volumetric_soil_water_layer_1" in first.bandNames().getInfo())
print("ERA5-Land grid:", first.projection().getInfo())                       # 0.1 degree

santiago = ee.Geometry.Point(-8.54, 42.88)   # Santiagos locatino lon, lat
t = first.select("temperature_2m").reduceRegion(ee.Reducer.first(), santiago, 11132).getInfo()
print("Santiago temperature on 1 Jan 2017 (K):", t)                          # roughly 275-285

# 2. Thelayers
for name, img in [("CORINE land cover 2018", ee.Image("COPERNICUS/CORINE/V20/100m/2018")), ("SRTM elevation (90 m)", ee.Image("CGIAR/SRTM90_V4")),
    ("GPW population density 2020", ee.ImageCollection("CIESIN/GPWv411/GPW_Population_Density").filterDate("2020-01-01", "2021-01-01").first()),
]:
    try:
        print(name, "-> bands:", img.bandNames().getInfo())
    except Exception as e:
        print(name, "-> PROBLEM:", e)