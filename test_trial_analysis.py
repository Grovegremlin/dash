#!/usr/bin/env python3
"""
Test script for the new trial analysis functionality
"""
import json
from analyze_studies import (
    create_product_identification_prompt,
    create_compact_regulatory_prompt,
    GeminiLLMService
)

# Sample trial data for testing
sample_trial_data = {
    "nctId": "NCT01290367",
    "briefTitle": "Safety and Preliminary Efficacy Study of Mesenchymal Precursor Cells (MPCs) in Subjects With Lumbar Back Pain",
    "officialTitle": "A Prospective, Double Blind, Controlled Study Evaluating Safety and Preliminary Efficacy of a Single Injection of Adult Mesenchymal Precursor Cells (MPCs) Combined With Hyaluronan in Subjects With Chronic Discogenic Lumbar Back Pain",
    "orgStudyId": "MSB-DR001",
    "organizationFullName": "Mesoblast, Ltd.",
    "organizationClass": "INDUSTRY",
    "overallStatus": "COMPLETED",
    "startDate": "2011-08",
    "primaryCompletionDate": "2013-07",
    "completionDate": "2015-07",
    "studyType": "INTERVENTIONAL",
    "phases": "PHASE2",
    "enrollmentCount": 100.0,
    "leadSponsorName": "Mesoblast, Ltd.",
    "responsiblePartyType": "SPONSOR",
    "healthyVolunteers": False,
    "sex": "ALL",
    "minimumAge": "18 Years",
    "stdAges": "ADULT, OLDER_ADULT",
    "hasResults": False,
    "referencesModule": None,
    "FDAOVERSIGHT": False,
    "LOCATIONS": [
        "Australia",
        "United States"
    ],
    "experimentalInterventionNames": [
        "Single Dose MPCs Injection",
        "Single Dose MPCs Injection"
    ]
}

# Sample product info for testing
sample_product_info = {
    "productName": "Rexlemestrocel-L (also known as MPC-06-ID)",
    "manufacturer": "Mesoblast, Ltd.",
    "source": "https://www.adisinsight.com/search/product/Rexlemestrocel-L",
    "method": "Inferred from sponsor (Mesoblast, Ltd.) pipeline and confirmed via web search"
}

def test_prompts():
    """Test the prompt creation functions"""
    print("Testing prompt creation functions...")
    
    # Test product identification prompt
    print("\n1. Testing create_product_identification_prompt:")
    product_prompt = create_product_identification_prompt(sample_trial_data)
    print("✓ Product identification prompt created successfully")
    print(f"Prompt length: {len(product_prompt)} characters")
    
    # Test regulatory analysis prompt  
    print("\n2. Testing create_compact_regulatory_prompt:")
    regulatory_prompt = create_compact_regulatory_prompt(sample_trial_data, sample_product_info)
    print("✓ Regulatory analysis prompt created successfully")
    print(f"Prompt length: {len(regulatory_prompt)} characters")
    
    return product_prompt, regulatory_prompt

def test_gemini_service():
    """Test the Gemini service initialization"""
    print("\n3. Testing Gemini service initialization:")
    try:
        service = GeminiLLMService()
        print("✓ Gemini service initialized successfully")
        return service
    except Exception as e:
        print(f"❌ Failed to initialize Gemini service: {e}")
        print("Note: This is expected if GOOGLE_API_KEY is not set")
        return None

def test_analysis(service, product_prompt, regulatory_prompt):
    """Test the actual analysis (only if service is available)"""
    if not service:
        print("\n4. Skipping analysis test (no Gemini service)")
        return
    
    print("\n4. Testing analysis with Gemini:")
    try:
        # Test product identification
        print("Testing product identification...")
        product_result = service.analyze_with_grounding(product_prompt)
        print("✓ Product identification completed")
        print(f"Result length: {len(product_result)} characters")
        
        # Test regulatory analysis
        print("Testing regulatory analysis...")
        regulatory_result = service.analyze_with_grounding(regulatory_prompt)
        print("✓ Regulatory analysis completed")
        print(f"Result length: {len(regulatory_result)} characters")
        
        return product_result, regulatory_result
        
    except Exception as e:
        print(f"❌ Analysis failed: {e}")
        return None, None

if __name__ == "__main__":
    print("🧪 Testing Trial Analysis Functionality")
    print("=" * 50)
    
    # Test prompt creation
    product_prompt, regulatory_prompt = test_prompts()
    
    # Test Gemini service
    service = test_gemini_service()
    
    # Test analysis if service is available
    results = test_analysis(service, product_prompt, regulatory_prompt)
    
    print("\n" + "=" * 50)
    print("🎉 Test completed!")
    print("\nTo use the functionality in your Plotly app:")
    print("1. Make sure you have GOOGLE_API_KEY set in your .env file")
    print("2. Run your app with: python app.py")
    print("3. Click 'Search References' to load trials")
    print("4. For each trial, use the 'Identify Product' button")
    print("5. Copy the JSON output and paste it into the regulatory analysis input")
    print("6. Click 'Analyze Regulatory Status' to get regulatory information")
