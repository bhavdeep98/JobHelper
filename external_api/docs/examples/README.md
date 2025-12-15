# Integration Examples

Code examples for integrating with the JobHelper External API in various programming languages.

## Available Examples

### Python
- [**Basic Integration**](./python/basic_integration.py) - Simple resume matching example
- [**Advanced Usage**](./python/advanced_usage.py) - Complete integration with error handling
- [**Async Client**](./python/async_client.py) - Asynchronous API client
- [**Django Integration**](./python/django_example.py) - Django web app integration

### JavaScript/Node.js
- [**Basic Integration**](./javascript/basic_integration.js) - Simple API calls with fetch
- [**Express.js Integration**](./javascript/express_example.js) - Express.js web server
- [**React Component**](./javascript/react_component.jsx) - React frontend component
- [**Async/Await Client**](./javascript/async_client.js) - Modern async client

### Java
- [**Spring Boot Integration**](./java/SpringBootExample.java) - Spring Boot application
- [**Basic Client**](./java/BasicClient.java) - Simple Java HTTP client
- [**OkHttp Client**](./java/OkHttpClient.java) - OkHttp-based client

### cURL
- [**Basic Commands**](./curl/basic_commands.sh) - Essential cURL examples
- [**Complete Workflow**](./curl/complete_workflow.sh) - End-to-end workflow

### Postman
- [**Collection**](./postman/JobHelper-API.json) - Complete Postman collection
- [**Environment**](./postman/environment.json) - Environment variables

## Quick Start Examples

### Python Quick Start

```python
import requests
import json

class JobHelperClient:
    def __init__(self, api_key, base_url="https://api.jobhelper.com/v1"):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    def match_resume(self, resume_data):
        """Match a resume against available companies."""
        url = f"{self.base_url}/match/resume"
        payload = {"resume": resume_data}
        
        response = requests.post(url, headers=self.headers, json=payload)
        response.raise_for_status()
        return response.json()

# Usage
client = JobHelperClient("your-api-key")

resume = {
    "name": "John Doe",
    "email": "john@example.com",
    "skills": [
        {"name": "Python", "level": "advanced", "years_experience": 5}
    ],
    "experience": [
        {
            "title": "Software Engineer",
            "company": "Tech Corp",
            "duration": "3 years",
            "description": "Built web applications"
        }
    ]
}

matches = client.match_resume(resume)
print(f"Found {len(matches['matches'])} matches")
```

### JavaScript Quick Start

```javascript
class JobHelperClient {
    constructor(apiKey, baseUrl = 'https://api.jobhelper.com/v1') {
        this.apiKey = apiKey;
        this.baseUrl = baseUrl;
        this.headers = {
            'Authorization': `Bearer ${apiKey}`,
            'Content-Type': 'application/json'
        };
    }

    async matchResume(resumeData) {
        const response = await fetch(`${this.baseUrl}/match/resume`, {
            method: 'POST',
            headers: this.headers,
            body: JSON.stringify({ resume: resumeData })
        });

        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }

        return response.json();
    }
}

// Usage
const client = new JobHelperClient('your-api-key');

const resume = {
    name: 'Jane Smith',
    email: 'jane@example.com',
    skills: [
        { name: 'React', level: 'advanced', years_experience: 4 }
    ],
    experience: [
        {
            title: 'Frontend Developer',
            company: 'Web Solutions',
            duration: '2 years',
            description: 'Built React applications'
        }
    ]
};

client.matchResume(resume)
    .then(matches => {
        console.log(`Found ${matches.matches.length} matches`);
    })
    .catch(error => {
        console.error('Error:', error);
    });
```

### Java Quick Start

```java
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.URI;
import com.fasterxml.jackson.databind.ObjectMapper;

public class JobHelperClient {
    private final String apiKey;
    private final String baseUrl;
    private final HttpClient httpClient;
    private final ObjectMapper objectMapper;

    public JobHelperClient(String apiKey) {
        this.apiKey = apiKey;
        this.baseUrl = "https://api.jobhelper.com/v1";
        this.httpClient = HttpClient.newHttpClient();
        this.objectMapper = new ObjectMapper();
    }

    public MatchResponse matchResume(ResumeData resumeData) throws Exception {
        String json = objectMapper.writeValueAsString(
            Map.of("resume", resumeData)
        );

        HttpRequest request = HttpRequest.newBuilder()
            .uri(URI.create(baseUrl + "/match/resume"))
            .header("Authorization", "Bearer " + apiKey)
            .header("Content-Type", "application/json")
            .POST(HttpRequest.BodyPublishers.ofString(json))
            .build();

        HttpResponse<String> response = httpClient.send(
            request, 
            HttpResponse.BodyHandlers.ofString()
        );

        if (response.statusCode() != 200) {
            throw new RuntimeException("API error: " + response.statusCode());
        }

        return objectMapper.readValue(response.body(), MatchResponse.class);
    }
}
```

## Error Handling Examples

### Python Error Handling

```python
import requests
from requests.exceptions import RequestException

def safe_api_call(client, resume_data, max_retries=3):
    """Make API call with proper error handling and retries."""
    
    for attempt in range(max_retries):
        try:
            response = client.match_resume(resume_data)
            return response
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:  # Rate limited
                retry_after = int(e.response.headers.get('Retry-After', 60))
                print(f"Rate limited. Waiting {retry_after} seconds...")
                time.sleep(retry_after)
                continue
            elif e.response.status_code == 400:  # Validation error
                error_data = e.response.json()
                print(f"Validation error: {error_data['error']['message']}")
                return None
            else:
                raise
                
        except RequestException as e:
            print(f"Request failed (attempt {attempt + 1}): {e}")
            if attempt == max_retries - 1:
                raise
            time.sleep(2 ** attempt)  # Exponential backoff
```

### JavaScript Error Handling

```javascript
async function safeApiCall(client, resumeData, maxRetries = 3) {
    for (let attempt = 0; attempt < maxRetries; attempt++) {
        try {
            return await client.matchResume(resumeData);
            
        } catch (error) {
            if (error.status === 429) {  // Rate limited
                const retryAfter = error.headers.get('Retry-After') || 60;
                console.log(`Rate limited. Waiting ${retryAfter} seconds...`);
                await new Promise(resolve => setTimeout(resolve, retryAfter * 1000));
                continue;
            } else if (error.status === 400) {  // Validation error
                const errorData = await error.json();
                console.error('Validation error:', errorData.error.message);
                return null;
            } else if (attempt === maxRetries - 1) {
                throw error;
            }
            
            // Exponential backoff
            await new Promise(resolve => 
                setTimeout(resolve, Math.pow(2, attempt) * 1000)
            );
        }
    }
}
```

## Rate Limiting Examples

### Python Rate Limiting

```python
import time
from datetime import datetime, timedelta

class RateLimitedClient:
    def __init__(self, api_key, requests_per_minute=100):
        self.client = JobHelperClient(api_key)
        self.requests_per_minute = requests_per_minute
        self.request_times = []
    
    def _wait_if_needed(self):
        """Wait if we're approaching rate limits."""
        now = datetime.now()
        # Remove requests older than 1 minute
        self.request_times = [
            t for t in self.request_times 
            if now - t < timedelta(minutes=1)
        ]
        
        if len(self.request_times) >= self.requests_per_minute:
            sleep_time = 60 - (now - self.request_times[0]).seconds
            if sleep_time > 0:
                time.sleep(sleep_time)
    
    def match_resume(self, resume_data):
        """Rate-limited resume matching."""
        self._wait_if_needed()
        self.request_times.append(datetime.now())
        return self.client.match_resume(resume_data)
```

## Async Processing Examples

### Python Async Processing

```python
import asyncio
import aiohttp

async def handle_async_request(client, resume_data):
    """Handle potentially async API responses."""
    
    response = await client.match_resume(resume_data)
    
    if response.get('status') == 'processing':
        # Handle async response
        request_id = response['request_id']
        status_url = response['status_url']
        
        print(f"Request {request_id} is processing...")
        
        while True:
            await asyncio.sleep(5)  # Poll every 5 seconds
            
            status_response = await client.get_status(request_id)
            
            if status_response['status'] == 'completed':
                return status_response['result']
            elif status_response['status'] == 'failed':
                raise Exception(f"Request failed: {status_response['error']}")
            
            print(f"Still processing... {status_response.get('progress', 0)}%")
    
    return response
```

## Batch Processing Examples

### Python Batch Processing

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

async def process_resumes_batch(client, resumes, batch_size=10):
    """Process multiple resumes efficiently."""
    
    results = []
    
    # Process in batches to respect rate limits
    for i in range(0, len(resumes), batch_size):
        batch = resumes[i:i + batch_size]
        
        # Process batch concurrently
        with ThreadPoolExecutor(max_workers=batch_size) as executor:
            batch_results = await asyncio.gather(*[
                asyncio.get_event_loop().run_in_executor(
                    executor, client.match_resume, resume
                )
                for resume in batch
            ])
        
        results.extend(batch_results)
        
        # Wait between batches to avoid rate limiting
        if i + batch_size < len(resumes):
            await asyncio.sleep(1)
    
    return results
```

## Testing Examples

### Python Unit Tests

```python
import unittest
from unittest.mock import Mock, patch
import responses

class TestJobHelperClient(unittest.TestCase):
    
    def setUp(self):
        self.client = JobHelperClient("test-api-key")
        self.sample_resume = {
            "name": "Test User",
            "email": "test@example.com",
            "skills": [{"name": "Python", "level": "advanced"}],
            "experience": [{"title": "Engineer", "company": "Corp", "duration": "2 years"}]
        }
    
    @responses.activate
    def test_successful_match(self):
        """Test successful resume matching."""
        responses.add(
            responses.POST,
            "https://api.jobhelper.com/v1/match/resume",
            json={
                "matches": [
                    {
                        "recommendation_id": "rec_123",
                        "company": {"id": 1, "name": "Test Company"},
                        "match_score": 85,
                        "confidence": 0.8
                    }
                ],
                "total_matches": 1
            },
            status=200
        )
        
        result = self.client.match_resume(self.sample_resume)
        
        self.assertEqual(len(result["matches"]), 1)
        self.assertEqual(result["matches"][0]["match_score"], 85)
    
    @responses.activate
    def test_validation_error(self):
        """Test handling of validation errors."""
        responses.add(
            responses.POST,
            "https://api.jobhelper.com/v1/match/resume",
            json={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid resume data"
                }
            },
            status=400
        )
        
        with self.assertRaises(requests.exceptions.HTTPError):
            self.client.match_resume(self.sample_resume)
```

---

**Explore the examples** in the language-specific directories for complete, runnable code samples with detailed comments and error handling.