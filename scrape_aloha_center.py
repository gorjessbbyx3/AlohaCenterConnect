import trafilatura
import json
import re
from bs4 import BeautifulSoup

def get_website_text_content(url: str) -> str:
    """
    Get the main text content of the website using trafilatura.
    """
    downloaded = trafilatura.fetch_url(url)
    text = trafilatura.extract(downloaded)
    return text

def scrape_services():
    """
    Scrape services from the Aloha Light Center website.
    """
    url = "https://aloha-center.org/services"
    content = get_website_text_content(url)
    
    if not content:
        print("Failed to get content from the services page")
        return []
    
    # Parse HTML with BeautifulSoup for better structure handling
    soup = BeautifulSoup(content, 'html.parser')
    
    services = []
    
    # Look for service elements (this might need adjustment based on website structure)
    service_elements = soup.find_all(['h3', 'h2'])
    
    for element in service_elements:
        service_name = element.get_text().strip()
        # Skip empty names or headers
        if not service_name or len(service_name) < 3:
            continue
            
        # Try to find description and price near the service name
        description = ""
        price = ""
        duration = 60  # Default duration in minutes
        
        # Look for description in next elements
        next_element = element.find_next(['p', 'div'])
        if next_element:
            description = next_element.get_text().strip()
            
            # Try to extract price if it's in the description
            price_match = re.search(r'\$(\d+(\.\d+)?)', description)
            if price_match:
                price = float(price_match.group(1))
            else:
                price = 0.0  # Default price
                
        services.append({
            'name': service_name,
            'description': description,
            'price': price,
            'duration': duration,
            'category': 'General Services'
        })
    
    return services

def scrape_packages():
    """
    Scrape packages from the Aloha Light Center website.
    """
    url = "https://aloha-center.org/packages"
    content = get_website_text_content(url)
    
    if not content:
        # Try the services page if packages page doesn't exist
        url = "https://aloha-center.org/services"
        content = get_website_text_content(url)
        if not content:
            print("Failed to get content from the packages page")
            return []
    
    # Parse HTML with BeautifulSoup
    soup = BeautifulSoup(content, 'html.parser')
    
    packages = []
    
    # Look for package elements
    package_elements = soup.find_all(['h2', 'h3'])
    
    for element in package_elements:
        package_name = element.get_text().strip()
        
        # Filter for likely package names
        if 'package' in package_name.lower() or 'bundle' in package_name.lower():
            description = ""
            price = 0.0
            
            # Look for description in next elements
            next_element = element.find_next(['p', 'div'])
            if next_element:
                description = next_element.get_text().strip()
                
                # Try to extract price
                price_match = re.search(r'\$(\d+(\.\d+)?)', description)
                if price_match:
                    price = float(price_match.group(1))
            
            packages.append({
                'name': package_name,
                'description': description,
                'price': price,
                'is_active': True
            })
    
    return packages

if __name__ == "__main__":
    services = scrape_services()
    packages = scrape_packages()
    
    print(f"Found {len(services)} services and {len(packages)} packages")
    
    # Save to JSON file
    with open('aloha_center_services.json', 'w') as f:
        json.dump({"services": services, "packages": packages}, f, indent=2)
    
    print("Services and packages saved to aloha_center_services.json")