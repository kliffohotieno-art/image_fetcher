import requests
import os
import hashlib
from urllib.parse import urlparse, urlsplit, urljoin
from typing import Tuple, List, Dict, Any
from bs4 import BeautifulSoup 
from concurrent.futures import ThreadPoolExecutor

# --- Configuration (Set by C.L.I.V.E.) ---
DOWNLOAD_DIR = "Fetched_Images"
TIMEOUT_SECONDS = 15
MAX_CONCURRENT_FETCHERS = 5 

# The professional 'boss' User-Agent is still required for the first access
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8'
}

# --- Core Functions (Refined) ---

def get_filename_from_url(url: str) -> str:
    """Generates a safe filename based on the URL path and query to ensure uniqueness."""
    path = urlsplit(url).path
    filename = os.path.basename(path)
    
    # If the filename is generic (like 'download.aspx') or empty, use a hash of the full URL
    if not filename or filename.split('.')[-1] not in ('jpg', 'jpeg', 'png', 'gif'):
        url_hash = hashlib.sha256(url.encode()).hexdigest()[:10]
        # Attempt to guess extension from path, or default to .jpg
        ext = path.split('.')[-1] if '.' in path and len(path.split('.')[-1]) < 5 else 'jpg'
        return f"extracted_image_{url_hash}.{ext}"
        
    return filename

def extract_image_links(base_url: str, html_content: str) -> List[str]:
    """
    Parses HTML content to find and return direct image links.
    (The C.L.I.V.E. power move to find the real targets.)
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    image_links = set()
    
    # Search for <img> tags and check their 'src' or 'data-src' attributes
    for img in soup.find_all('img'):
        link = img.get('src') or img.get('data-src') # Look for both standard and lazy-loaded sources
        
        if link:
            # Construct a full URL from a relative path (e.g., 'images/pic.jpg')
            absolute_link = urljoin(base_url, link)
            
            # Simple heuristic check for image extensions
            if any(ext in absolute_link.lower() for ext in ['.jpg', '.jpeg', '.png', '.gif']):
                # Filter out small/spacer images by checking for common thumbnail paths/sizes
                if not any(keyword in absolute_link.lower() for keyword in ['icon', 'thumb', 'spacer', 'logo', 'preview']):
                    image_links.add(absolute_link)

    return list(image_links)


def fetch_and_save_image(url: str, download_dir: str, file_hashes: set) -> Tuple[bool, str]:
    """
    Fetches a single image content and saves it, includes duplicate and error checks.
    """
    try:
        # Fetch the image content (no stream needed here as size check is omitted for simplicity)
        response = requests.get(url, timeout=TIMEOUT_SECONDS, headers=HEADERS)
        response.raise_for_status() 

        content_type = response.headers.get('Content-Type', '').lower()
        if 'image' not in content_type:
            return False, f"URL does not point to an image. Content-Type: {content_type}"
        
        content = response.content
        
        # Check for Duplicates
        content_hash = hashlib.sha256(content).hexdigest()
        if content_hash in file_hashes:
            return False, "Skipped: Image content is a duplicate of an already downloaded file."
        
        # Save the image
        filename = get_filename_from_url(url)
        filepath = os.path.join(download_dir, filename)

        with open(filepath, 'wb') as f:
            f.write(content)
        
        file_hashes.add(content_hash)
        
        return True, f"Successfully fetched: {filename}\n✓ Image saved to {filepath}"

    # Error Handling (Respect)
    except requests.exceptions.RequestException as e:
        # Provide a specific message for connection/timeout issues
        error_type = type(e).__name__
        return False, f"Connection error ({error_type}): Failed to fetch direct link {url}."
    except Exception as e:
        return False, f"An unexpected error occurred: {e}"


def clive_concurrent_fetcher(urls: List[str]):
    """
    The C.L.I.V.E. Orchestrator. Fetches, extracts links, and concurrently downloads images.
    """
    print("--- C.L.I.V.E. Orchestrator Initiated: Finding True Targets ---")
    
    # 1. Setup
    try:
        os.makedirs(DOWNLOAD_DIR, exist_ok=True)
        print(f"Directory '{DOWNLOAD_DIR}' ready.")
        
        # Load hashes for duplicate checking
        file_hashes = set()
        for filename in os.listdir(DOWNLOAD_DIR):
             filepath = os.path.join(DOWNLOAD_DIR, filename)
             if os.path.isfile(filepath):
                try:
                    with open(filepath, 'rb') as f:
                        file_hashes.add(hashlib.sha256(f.read()).hexdigest())
                except: continue
        print(f"Found {len(file_hashes)} existing unique images to check against.")

    except OSError as e:
        print(f"✗ File System Error: Could not prepare directory '{DOWNLOAD_DIR}': {e}")
        return

    # 2. Extract Links from Base URLs
    direct_image_urls = set()
    
    for base_url in urls:
        print(f"\nScanning Base URL: {base_url}...")
        try:
            # First, fetch the HTML content of the base URL
            response = requests.get(base_url, timeout=TIMEOUT_SECONDS, headers=HEADERS)
            response.raise_for_status()

            # The C.L.I.V.E. power-up: Extract the hidden image links
            links = extract_image_links(base_url, response.text)
            
            if not links:
                print(f" No static image links found on {base_url}. (Site might use JavaScript for loading images.)")
                continue
                
            print(f" Found {len(links)} potential direct image links.")
            direct_image_urls.update(links)

        except requests.exceptions.HTTPError as e:
             print(f" Failed to access webpage: HTTP Status Code {e.response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f" Connection error while fetching HTML for {base_url}.")

    # 3. Concurrent Download of Direct Links
    if not direct_image_urls:
        print("\nNo direct image targets were identified. C.L.I.V.E. mission aborted.")
        return

    print(f"\n--- Initiating Concurrent Download of {len(direct_image_urls)} Targets ---")
    
    tasks = [(url, DOWNLOAD_DIR, file_hashes) for url in direct_image_urls]
    
    with ThreadPoolExecutor(max_workers=MAX_CONCURRENT_FETCHERS) as executor:
        # Use executor.submit and futures to manage concurrent tasks
        futures = [executor.submit(fetch_and_save_image, *task) for task in tasks]
        
        results = []
        for future in futures:
            results.append(future.result())

    # 4. Report Final Status
    print("\n--- Final C.L.I.V.E. Report ---")
    for success, message in results:
        prefix = "*" if success else "@"
        print(f"{prefix} {message}")
        print("-" * 20)

    print("\nConnection strengthened. Community enriched. Targets secured by C.L.I.V.E.")


if __name__ == "__main__":
    url_input = input("Please enter one or more image URLs (or base site URLs), separated by a comma: ")
    urls_to_process = [u.strip() for u in url_input.split(',') if u.strip()]
    
    if not urls_to_process:
        print("No URLs provided. C.L.I.V.E. stands down.")
    else:
        clive_concurrent_fetcher(urls_to_process)