"""Initial three-minute weather direction; not yet bound to scene geometry."""
from waxworks.environment.weather import WeatherKey,WeatherTimeline


def weather():
    return WeatherTimeline((
        WeatherKey(0,(3.5,.2,0),0,.1),
        WeatherKey(35,(4,.4,0),0,.4),
        WeatherKey(65,(5,1.5,0),4,1),
        WeatherKey(95,(6,2,0),12,1),
        WeatherKey(115,(5,1.7,0),10,1),
        WeatherKey(150,(3.5,.8,0),0,.7),
        WeatherKey(180,(3,.3,0),0,.15),
    ),seed=20261213,gust_fraction=.4,patch_metres=2.5,gust_seconds=1.7)
