import gi
import requests
import threading

# Require the exact versions of the system libraries
gi.require_version('Gtk', '3.0')
gi.require_version('AppIndicator3', '0.1')
from gi.repository import Gtk, AppIndicator3, GLib

class TopBarCrypto:
    def __init__(self):
        self.symbol = "BTCUSDT"
        self.interval_sec = 0.5 * 60  # 
        self.timer_id = None

        # Initialize the top bar indicator
        # 'accessories-calculator' is a standard icon name built into Ubuntu
        self.indicator = AppIndicator3.Indicator.new(
            "paxg_tracker",
            "accessories-calculator",
            AppIndicator3.IndicatorCategory.APPLICATION_STATUS
        )
        self.indicator.set_status(AppIndicator3.IndicatorStatus.ACTIVE)
        self.indicator.set_label(" PAXG: Loading... ", "PAXG: Loading...")
        
        # Attach the dropdown menu
        self.indicator.set_menu(self.build_menu())

        # Initial fetch & start background timer
        self.trigger_fetch()
        self.start_timer()

    def build_menu(self):
        menu = Gtk.Menu()

        # Settings Item
        item_settings = Gtk.MenuItem(label='Settings (Interval)')
        item_settings.connect('activate', self.open_settings)
        menu.append(item_settings)

        # Separator line
        separator = Gtk.SeparatorMenuItem()
        menu.append(separator)

        # Quit Item
        item_quit = Gtk.MenuItem(label='Quit')
        item_quit.connect('activate', Gtk.main_quit)
        menu.append(item_quit)

        menu.show_all()
        return menu

    def start_timer(self):
        # Clear existing timer if settings were changed
        if self.timer_id:
            GLib.source_remove(self.timer_id)
        # GLib timers loop continuously as long as the triggered function returns True
        self.timer_id = GLib.timeout_add_seconds(self.interval_sec, self.trigger_fetch)

    def trigger_fetch(self):
        # Fetching network data blocks the UI thread, so we push it to the background
        thread = threading.Thread(target=self.fetch_price)
        thread.daemon = True
        thread.start()
        return True # Keeps the GLib timer alive

    def fetch_price(self):
        try:
            url = f"https://api.binance.com/api/v3/ticker/price?symbol={self.symbol}"
            
            # Disguise the script as a normal web browser
            headers = {
                'User-Agent': 'Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/117.0'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()  # This forces the script to recognize HTTP errors like 403 or 404
            
            data = response.json()
            price = float(data['price'])
            label_text = f" PAXG: ${price:,.2f} "
            
            # Update the top bar safely from the background thread
            GLib.idle_add(self.indicator.set_label, label_text, label_text)
            
        except Exception as e:
            # This prints the exact error to your terminal so we can debug if it fails again
            print(f"Fetch Error: {e}") 
            GLib.idle_add(self.indicator.set_label, " PAXG: ERROR ", "PAXG: ERROR")
    def open_settings(self, source):
        # Create a native GTK popup dialog
        dialog = Gtk.MessageDialog(
            transient_for=None,
            flags=0,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text="Update Interval"
        )
        dialog.format_secondary_text("Enter the refresh interval in minutes:")
        
        # Add input field
        box = dialog.get_content_area()
        entry = Gtk.Entry()
        entry.set_text(str(int(self.interval_sec / 60)))
        box.add(entry)
        dialog.show_all()
        
        # Capture user response
        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            try:
                new_minutes = int(entry.get_text())
                if new_minutes > 0:
                    self.interval_sec = new_minutes * 60
                    self.start_timer()   # Restart timer with new interval
                    self.trigger_fetch() # Instantly update the price
            except ValueError:
                pass # Ignore invalid inputs like text
        
        dialog.destroy()

if __name__ == "__main__":
    TopBarCrypto()
    Gtk.main()