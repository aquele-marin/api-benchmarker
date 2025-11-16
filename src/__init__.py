import requests
import time
import concurrent.futures
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, Any, List, Tuple

TESTING_ENDPOINTS = {
    "Express.js": {
        "url": "http://localhost:3000/api/items",
        "method": "GET",
        "payload": None,
    },
    "Django RF": {
        "url": "http://localhost:8000/api/items",
        "method": "GET",
        "payload": None,
    }
}

TOTAL_REQUESTS = 1000
THREADS = 4
REQUEST_TIMEOUT = 10

def request(url: str, method: str, payload: Dict[str, Any] = None) -> Tuple[bool, float, int]:
    start_time = time.perf_counter()
    try:
        if method == "GET":
            response = requests.get(url, timeout=REQUEST_TIMEOUT)
        elif method == "POST":
            response = requests.post(url, json=payload, timeout=REQUEST_TIMEOUT)
        elif method == "PUT":
            response = requests.put(url, json=payload, timeout=REQUEST_TIMEOUT)
            
        end_time = time.perf_counter()
        latency_ms = (end_time - start_time) * 1000
        
        sucesso = response.status_code < 400
        return (sucesso, latency_ms, response.status_code)
        
    except requests.exceptions.RequestException as e:
        end_time = time.perf_counter()
        latency_ms = (end_time - start_time) * 1000
        print(f"Request error: {e}")
        return (False, latency_ms, 0)

def benchmark(url: str, method: str, payload: Dict[str, Any], num_requests: int, concurrency: int) -> Tuple[float, List[float], int, int]:
    print(f"Starting benchmark with {concurrency} threads to {num_requests} requests...")
    
    success_latency = []
    success_requests = 0
    failed_requests = 0
    
    starting_time = time.perf_counter()
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(request, url, method, payload) for _ in range(num_requests)]
        
        for future in concurrent.futures.as_completed(futures):
            try:
                success, latency, status = future.result()
                
                if success:
                    success_latency.append(latency)
                    success_requests += 1
                else:
                    failed_requests += 1
            except Exception as e:
                print(f"Failed to obtain result of thread: {e}")
                failed_requests += 1
                
    end_time = time.perf_counter()
    total_time = end_time - starting_time
    
    return (total_time, success_latency, success_requests, failed_requests)

def build_metrics(benchmark_name: str, total_time: float, latencies: List[float], success_count: int, failure_count: int) -> Dict[str, Any]:
    if not latencies:
        print("No requests had success. Couldnt calculate metrics.")
        return {}

    requests_per_second = success_count / total_time
    total_req = success_count + failure_count
    
    metricas = {
        "Name": benchmark_name,
        "Total time (s)": round(total_time, 2),
        "Requests per second (RPS)": round(requests_per_second, 2),
        "Total requests": total_req,
        "Success": success_count,
        "Fails": failure_count,
        "Average Latency (ms)": round(np.mean(latencies), 2),
        "Median Latency (p50) (ms)": round(np.percentile(latencies, 50), 2),
        "Latency p95 (ms)": round(np.percentile(latencies, 95), 2),
        "Latency p99 (ms)": round(np.percentile(latencies, 99), 2),
        "Min Latency (ms)": round(np.min(latencies), 2),
        "Max Latency (ms)": round(np.max(latencies), 2),
    }
    
    print("\n--- Benchmark metrics ---")
    for key, value in metricas.items():
        print(f"{key:<25}: {value}")
    print("-----------------------------\n")
    
    return metricas

def histogram_plot(latencies: List[float], metrics: Dict[str, Any], filename: str):
    if not latencies:
        print("No latency data to plot.")
        return
        
    plt.figure(figsize=(12, 7))
    sns.set_style("whitegrid")
    
    sns.histplot(latencies, bins=50, kde=True, color="blue")
    
    p50 = metrics["Median Latency (p50) (ms)"]
    p95 = metrics["Lantecy p95 (ms)"]
    avg = metrics["Average Latency (ms)"]
    
    plt.axvline(avg, color='red', linestyle='--', label=f'Average ({avg} ms)')
    plt.axvline(p50, color='orange', linestyle='-', label=f'Median (p50) ({p50} ms)')
    plt.axvline(p95, color='purple', linestyle=':', label=f'p95 ({p95} ms)')
    
    plt.title(f'Latency distribution - {metrics["Name"]}\n(RPS: {metrics["Requests per second (RPS)"]})', fontsize=16)
    plt.xlabel('Request Latency (ms)', fontsize=12)
    plt.ylabel('Count (Frequency)', fontsize=12)
    plt.legend()
    
    plt.savefig(filename)
    print(f"Chart saved in: {filename}")
    # plt.show()

if __name__ == "__main__":
    results = []
    
    for name, config in TESTING_ENDPOINTS.items():
        print(f"==========================================================")
        print(f"STARTING BENCHMARK: {name}")
        print(f"URL: {config['url']} | Method: {config['method']}")
        print(f"==========================================================")
        
        total_time, latencies, success, failures = benchmark(
            url=config['url'],
            method=config['method'],
            payload=config['payload'],
            num_requests=TOTAL_REQUESTS,
            concurrency=THREADS
        )
        
        if latencies:
            metrics = build_metrics(
                benchmark_name=name,
                total_time=total_time,
                latencies=latencies,
                success_count=success,
                failure_count=failures
            )
            results.append(metrics)
            
            histogram_plot(
                latencies=latencies,
                metrics=metrics,
                filename=f"benchmark_{name.replace(' ', '_')}.png"
            )
        else:
            print("Benchmark failed. No requests had success..")
        
        print(f"\nBenchmark {name} finished.\n")

    print("==========================================================")
    print("Benchmark of all endpoints completed.")