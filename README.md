# Reclaim Energy Heat Pump (v2) Integration

![Example Screenshot](example.png)

This integration supports heat pump hot water systems from Reclaim Energy which
use the wifi-enabled "v2" controller.

It currently exposes the following entities:

- Water Temperature (at bottom sensor)
- Ambient Temperature
- Heat Pump State (Running / Not Running)
- Run Status (On, Boost On, On (Legionella), Purging, Off, etc.)
- Power
- Boost switch (Current boost state and ability to turn boost on and off)

A Problem binary sensor, Error and Faults text sensors, firmware and hardware
version, tank model, current cycle, off-peak/PV windows, and boost and holiday
run times are also reported (read-only), along with PV Input Status. See
[error codes](docs/error-codes.md) and the [register list](docs/app-registers.md).

The Error Code (with history), Fault Flags, holiday and default on/off
temperatures, controller clock, Wi-Fi Signal and Wi-Fi Channel are disabled by
default.

Additional sensors and controls are also available, but disabled by default.

To integrate the Power sensor into the energy dashboard, use the "Integral
Sensor" helper to create a Left Riemann sum sensor based on the reclaim power
sensor, this will produce accumulating KWh for use in energy dashboard.

# Exporting history

The `reclaimenergy.export_history` action writes the readings and fault log held
in Reclaim Energy's cloud to CSV files in the `reclaim_export` folder of your
Home Assistant config. It exports the last 30 days unless you give a start and
end date. Times are the controller's local time. Long ranges make many requests,
so avoid scheduling them. A notification then
offers download links that work for one hour. This relies on the same guest access as the Reclaim
app, which Reclaim could change at any time.

# Installation

The simplest method is using 'HACS':

- Go to HACS / Integrations
- Click the 3 dots in the top right
- Select "Custom repositories"
- Add the repository URL
- Select category Integration
- Click ADD
- Now from HACS / Integrations you can find Reclaim Energy and click Download
- Restart Home Assistant

Now you can add the integration using the ADD INTERGATION button in Settings / Devices & services, search for Reclaim Energy.
It will ask you for your Unique Device ID. This is the 17 digit number found on the sticker on the controller or with the instruction booklet.
