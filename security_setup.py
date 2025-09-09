import argparse
import threading
import requests
import time
from urllib.parse import urlparse
import random
import json
from datetime import datetime
import sys
import signal

class StressEngine:
    def __init__(self):
        self.is_running = False
        self.threads = []
        self.result = {'success': 0, 'fail': 0}
        self.start_time = None
        self.request_timestamps = []
        
    def worker(self, target_url, thread_id, requests_count, user_agents, timeout):
        for i in range(requests_count):
            if not self.is_running:
                break
            try:
                headers = {
                    'User-Agent': random.choice(user_agents),
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                    'Connection': 'keep-alive'
                }
                
                start_time = time.time()
                r = requests.get(target_url, headers=headers, timeout=timeout)
                end_time = time.time()
                
                if r.status_code == 200:
                    self.result['success'] += 1
                    self.request_timestamps.append((end_time, 'success', end_time - start_time))
                    print(f"[+] Thread {thread_id}: Request {i+1} successful (Status: {r.status_code})")
                else:
                    self.result['fail'] += 1
                    self.request_timestamps.append((end_time, 'fail', end_time - start_time))
                    print(f"[-] Thread {thread_id}: Request {i+1} failed (Status: {r.status_code})")
                    
            except Exception as e:
                self.result['fail'] += 1
                self.request_timestamps.append((time.time(), 'error', 0))
                print(f"[!] Thread {thread_id}: Request {i+1} error: {str(e)}")

    def start_attack(self, target_url, port, thread_count, requests_per_thread, timeout=5):
        parsed = urlparse(target_url)
        if not parsed.scheme:
            target_url = f"http://{target_url}:{port}"
        
        self.is_running = True
        self.result = {'success': 0, 'fail': 0}
        self.threads = []
        self.start_time = time.time()
        self.request_timestamps = []
        
        # User-Agents for realism
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15'
        ]
        
        print(f"[*] Starting stress test on {target_url}")
        print(f"[*] Using {thread_count} threads with {requests_per_thread} requests each")
        print(f"[*] Total requests: {thread_count * requests_per_thread}")
        print("[*] Press Ctrl+C to stop the attack\n")
        
        for i in range(thread_count):
            t = threading.Thread(
                target=self.worker, 
                args=(target_url, i, requests_per_thread, user_agents, timeout)
            )
            t.daemon = True
            t.start()
            self.threads.append(t)
        
        return target_url

    def stop_attack(self):
        self.is_running = False
        for t in self.threads:
            t.join(timeout=1.0)
        return self.result
    
    def get_stats(self):
        total = self.result['success'] + self.result['fail']
        success_rate = (self.result['success'] / total) * 100 if total > 0 else 0
        
        # Calculate requests per second
        current_time = time.time()
        elapsed = current_time - self.start_time if self.start_time else 0
        rps = total / elapsed if elapsed > 0 else 0
        
        return {
            'success': self.result['success'],
            'fail': self.result['fail'],
            'success_rate': success_rate,
            'total_requests': total,
            'rps': rps,
            'elapsed_time': elapsed
        }

def signal_handler(sig, frame):
    print("\n[*] Stopping attack...")
    engine.stop_attack()
    stats = engine.get_stats()
    
    print("\n" + "="*50)
    print("ATTACK SUMMARY")
    print("="*50)
    print(f"Target: {args.url}")
    print(f"Successful requests: {stats['success']}")
    print(f"Failed requests: {stats['fail']}")
    print(f"Success rate: {stats['success_rate']:.2f}%")
    print(f"Requests per second: {stats['rps']:.2f}")
    print(f"Elapsed time: {stats['elapsed_time']:.2f}s")
    print("="*50)
    
    sys.exit(0)

def main():
    global engine, args
    
    parser = argparse.ArgumentParser(description='Advanced Load Tester - Terminal Version')
    parser.add_argument('url', help='Target URL (e.g., http://example.com or example.com)')
    parser.add_argument('-p', '--port', type=int, default=80, help='Target port (default: 80)')
    parser.add_argument('-t', '--threads', type=int, default=50, help='Number of threads (default: 50)')
    parser.add_argument('-r', '--requests', type=int, default=100, help='Requests per thread (default: 100)')
    parser.add_argument('-T', '--timeout', type=int, default=5, help='Request timeout in seconds (default: 5)')
    
    args = parser.parse_args()
    
    # Register signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    
    engine = StressEngine()
    engine.start_attack(args.url, args.port, args.threads, args.requests, args.timeout)
    
    # Keep the main thread alive
    try:
        while engine.is_running:
            time.sleep(0.1)
            stats = engine.get_stats()
            
            # Auto-stop if we've completed all requests
            max_requests = args.threads * args.requests
            if stats['total_requests'] >= max_requests:
                break
                
    except KeyboardInterrupt:
        pass
    
    # Print final stats
    signal_handler(None, None)

if __name__ == '__main__':
    main()