from datetime import date, timedelta
import logging
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import *
from .api import *

_LOGGER = logging.getLogger(__name__)

class BusTrackerCoordinator(DataUpdateCoordinator):
    def __init__(
        self,
        hass: HomeAssistant,
        api_client: MoscowOpenDataApiClient,
        update_interval: timedelta,
        newday_shift_interval: timedelta,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"Bus Tracker coordinator",
            update_interval=update_interval,
        )
        self._api_client = api_client
        self._newday_shift_interval = newday_shift_interval
        self._routes = set()
        self._stops = []
        self._cached_data = None
        self._cached_date = None
        self._has_cache = False
        _LOGGER.debug(f"Created DataUpdateCoordinator, update {update_interval}, newday shift {newday_shift_interval}.")

    def add(self, route_id, stop_id) -> None:
        self._routes.add(route_id)
        self._stops.append((route_id, stop_id))

    async def _async_update_data(self):
        today = date.today()
        try:
            services = {}
            data = {}
            for route_id in self._routes:
              services[route_id] = await self._api_client.get_active_services_for_today(route_id, self._newday_shift_interval)
              data[route_id] = {}
              _LOGGER.debug(f"Got active_services for route {route_id}.")
    
            for route_id, stop_id in self._stops:
              srv = services[route_id]
              tt = await self._api_client.get_timetable(stop_id, route_id, srv)
              data[route_id][stop_id] = tt
              _LOGGER.debug(f"Got timetable for route {route_id}, stop {stop_id}.")

            # cache data (and today date) 
            self._cached_data = data
            self._cached_date = today
            self._has_cache = True
            return data
        except Exception:
            # return cached data only during same day. It's not valid for next day.
            if self._has_cache and self._cached_date == today:
                return self._cached_data
            raise        
