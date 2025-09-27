import tkinter as tk
from tkinter import messagebox, filedialog, ttk
import subprocess
import platform
import ipaddress
from concurrent.futures import ThreadPoolExecutor
import time

class IPSweeper:
    def __init__(self):
        self.root = tk.Tk()
        self.root.geometry('600x400')
        self.root.title('SweepR')
        self.root.resizable(False, False)
        self.active_devices = []
        self.setup_gui()

    def setup_gui(self):
        self.label = tk.Label(self.root, text='Enter IP Address: ')
        self.label.pack(anchor='w', pady=20, padx=10)

        self.ip_entry = tk.Entry(self.root)
        self.ip_entry.pack(anchor='w', pady=0, padx=10)

        self.start_button = tk.Button(self.root, text='Start Scanning', width=17, bg='gray70', command= self.start_scan)
        self.start_button.pack(anchor='w', pady=20, padx=10)

        self.save_button = tk.Button(self.root, text='Save File', width=17, bg='gray70', command= self.save_results)
        self.save_button.pack(anchor='w', pady=0, padx=10)

        self.clear_button = tk.Button(self.root, text='Clear Output', width=17, bg='gray70', command= self.clear_output)
        self.clear_button.pack(anchor='w', pady=0, padx=10)

        self.output_text = tk.Text(self.root, width=50, height=21)
        self.output_text.place(x=180, y=20)

        self.progress_bar = ttk.Progressbar(self.root, length=160, mode='determinate')
        self.progress_bar.place(x=10, y=350)

        self.scrollbar = tk.Scrollbar(self.root)
        self.scrollbar.place(x=580, y=21, height=361)
        self.output_text.config(yscrollcommand=self.scrollbar.set)
        self.scrollbar.config(command=self.output_text.yview)

        self.root.bind('<Return>', lambda event: self.start_scan())
        self.root.bind('<Escape>', lambda event: self.close())
        self.root.protocol('WM_DELETE_WINDOW', lambda: self.close())

    def ping_ip(self, ip):
        param = '-n' if platform.system().lower() == 'windows' else '-c'
        command = ['ping', param, '1', '-w', '100', str(ip)]
        try:
            output = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=1,
                text=True
            )
            return str(ip), output.returncode == 0
        except (subprocess.TimeoutExpired, subprocess.SubprocessError):
            return str(ip), False

    def sweep_ip_range(self, base_ip, max_workers=50):
        base = ipaddress.ip_address(base_ip)
        network = ipaddress.ip_network(f"{base}/24", strict=False)
        ip_list = [str(ipaddress.ip_address(int(base) & int(network.network_address)) + i) for i in range(255)]
        active_ips = []
        start_scan_message = f"\nScanning {len(ip_list)} IP addresses with {max_workers} workers...\n"
        self.output_text.insert(0.1, start_scan_message)
        self.root.update()

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            results = executor.map(self.ping_ip, ip_list)
            for ip, is_active in results:
                if is_active:
                    active_ips.append(ip)
                batch_output = f"Checked {ip}: {'Active' if is_active else 'Inactive'}\n"
                increment = 100 / len(ip_list)  # Percentage per IP
                self.progress_bar['value'] += increment
                self.output_text.insert(0.1, batch_output)
                self.root.update()
        return sorted(active_ips)

    def start_scan(self):
        self.output_text.delete(0.1, tk.END)
        self.start_button.config(state='disabled')
        self.save_button.config(state='disabled')
        self.clear_button.config(state='disabled')
        base_ip = self.ip_entry.get().strip()
        if not base_ip:
            messagebox.showerror('Error', 'Please enter an IP address')

        try:
            ipaddress.ip_address(base_ip)
        except ValueError:
            messagebox.showerror('Error', 'Invalid IP address format')

        start_time = time.time()
        scanning_range = f"Scanning IP range: {base_ip}/24\n"
        self.output_text.insert(tk.END, scanning_range)
        self.root.update()
        self.active_devices = self.sweep_ip_range(base_ip)

        if self.active_devices:
            devices_found = "Active devices found:\n\n"
            self.output_text.insert(0.1, devices_found)
            self.root.update()
            for ip in self.active_devices:
                self.output_text.insert(0.1, f'{ip}\n')
        else:
            no_devices_found = "No active devices found.\n\n"
            self.output_text.insert(0.1, no_devices_found)
            self.root.update()

        scan_complete = f"Scan completed in {time.time() - start_time:.2f} seconds.\n"
        self.output_text.insert(0.1, scan_complete)
        self.root.update()
        self.start_button.config(state='normal')
        self.save_button.config(state='normal')
        self.clear_button.config(state='normal')

    def save_results(self):
        """Save the scan results to a file."""
        if not self.active_devices:
            messagebox.showinfo('Info', 'No results to save.')
            return
        file = filedialog.asksaveasfile(defaultextension='.txt', filetypes=[("Text files", "*.txt")])
        if file:
            try:
                file.write('\n'.join(self.active_devices))
                file.close()
                self.output_text.insert(1.0, 'File saved.\n\n')
            except Exception as e:
                messagebox.showerror('Error', f'Failed to save file: {str(e)}')

    def clear_output(self):
        """Clear the text editor output."""
        self.output_text.delete(1.0, tk.END)
        self.progress_bar['value'] = 0

    def close(self):
        ask = messagebox.askokcancel('Exit', 'Would you like to exit?')
        if ask:
            self.root.destroy()

    def run(self):
        """Start the Tkinter main loop."""
        self.root.mainloop()

if __name__ == "__main__":
    app = IPSweeper()
    app.run()