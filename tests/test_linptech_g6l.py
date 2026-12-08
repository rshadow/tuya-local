"""Tests for the Linptech G6L local datapoints."""

import pytest

from custom_components.tuya_local.event import TuyaLocalEvent
from custom_components.tuya_local.helpers.device_config import get_config
from custom_components.tuya_local.number import TuyaLocalNumber
from custom_components.tuya_local.switch import TuyaLocalSwitch

from .helpers import assert_device_properties_set, mock_device


@pytest.fixture
def g6l(mocker):
    config = get_config("linptech_g6l_doorbell")
    state = {"2": 1, "3": 1, "6": False, "10": 1}
    assert config.matches_product("gznianheex1wcv5b")
    assert config.matches(state, [])
    return mock_device(state, mocker), list(config.all_entities())


def test_repeated_doorbell_calls(g6l, mocker):
    device, entities = g6l
    event = TuyaLocalEvent(device, next(e for e in entities if e.entity == "event"))
    trigger = mocker.patch.object(event, "_trigger_event")

    event.on_receive({"3": 1}, full_poll=False)
    trigger.assert_not_called()
    for _ in range(2):
        event.on_receive({"10": 1}, full_poll=False)
    assert trigger.call_args_list == [mocker.call("ring", {"doorbell_call": 1})] * 2
    event.on_receive({"10": 1}, full_poll=True)
    assert trigger.call_count == 2


@pytest.mark.asyncio
async def test_settings(g6l):
    device, entities = g6l
    numbers = {
        e.find_dps("value").id: TuyaLocalNumber(device, e)
        for e in entities
        if e.entity == "number"
    }
    for dp, low, high in (("2", 1, 40), ("3", 0, 8)):
        number = numbers[dp]
        assert (number.native_min_value, number.native_max_value) == (low, high)
        async with assert_device_properties_set(device, {dp: high}):
            await number.async_set_native_value(high)

    switch = TuyaLocalSwitch(device, next(e for e in entities if e.entity == "switch"))
    assert not switch.is_on
    async with assert_device_properties_set(device, {"6": True}):
        await switch.async_turn_on()
