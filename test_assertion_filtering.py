#!/usr/bin/env python3
"""
Test script to validate assertion filtering logic
"""

def test_assertion_matching():
    """Test the assertion matching logic"""
    
    # Sample assertion texts
    full_assertion = "In an inflammatory environment, defined by elevated circulating CRP, remestemcel-L administration yielded at least transient meaningful pulmonary and functional improvements."
    
    # Test cases
    test_cases = [
        {
            'stored_assertion': full_assertion,
            'selected_assertion': full_assertion,
            'should_match': True,
            'description': 'Exact match'
        },
        {
            'stored_assertion': full_assertion[:80] + "...",
            'selected_assertion': full_assertion,
            'should_match': True,
            'description': 'Truncated vs full'
        },
        {
            'stored_assertion': full_assertion,
            'selected_assertion': full_assertion[:80] + "...",
            'should_match': True,
            'description': 'Full vs truncated'
        },
        {
            'stored_assertion': "elevated circulating CRP, remestemcel-L administration yielded",
            'selected_assertion': full_assertion,
            'should_match': True,
            'description': 'Substring match'
        },
        {
            'stored_assertion': "Different assertion about safety outcomes",
            'selected_assertion': full_assertion,
            'should_match': False,
            'description': 'No match - different assertion'
        }
    ]
    
    print("Testing Assertion Matching Logic")
    print("=" * 50)
    
    for i, test_case in enumerate(test_cases, 1):
        stored = test_case['stored_assertion'].lower().strip()
        selected = test_case['selected_assertion'].lower().strip()
        
        # Test the improved matching logic
        exact_match = selected == stored
        
        # Handle truncated text by removing "..." and checking
        selected_clean = selected.replace("...", "").strip()
        stored_clean = stored.replace("...", "").strip()
        
        substring_match = (selected_clean in stored_clean or 
                         stored_clean in selected_clean or
                         selected in stored or 
                         stored in selected)
        
        # For longer assertions, test word overlap
        if len(selected) >= 50:
            selected_words = set(w for w in selected_clean.split() if w and w != "...")
            stored_words = set(w for w in stored_clean.split() if w and w != "...")
            
            if selected_words and stored_words:
                intersection = selected_words.intersection(stored_words)
                union = selected_words.union(stored_words)
                overlap_percentage = len(intersection) / len(union) if union else 0
                
                # More lenient matching for truncated text
                min_overlap = min(len(selected_words), len(stored_words))
                coverage_percentage = len(intersection) / min_overlap if min_overlap > 0 else 0
                
                word_overlap_match = overlap_percentage > 0.6 or coverage_percentage > 0.8
            else:
                word_overlap_match = False
        else:
            word_overlap_match = False
        
        actual_match = exact_match or substring_match or word_overlap_match
        
        print(f"\nTest {i}: {test_case['description']}")
        print(f"Selected: {test_case['selected_assertion'][:80]}{'...' if len(test_case['selected_assertion']) > 80 else ''}")
        print(f"Stored:   {test_case['stored_assertion'][:80]}{'...' if len(test_case['stored_assertion']) > 80 else ''}")
        print(f"Expected: {'MATCH' if test_case['should_match'] else 'NO MATCH'}")
        print(f"Actual:   {'MATCH' if actual_match else 'NO MATCH'}")
        print(f"Result:   {'✅ PASS' if actual_match == test_case['should_match'] else '❌ FAIL'}")
        
        if len(selected) >= 50:
            selected_words = set(selected.split())
            stored_words = set(stored.split())
            if selected_words and stored_words:
                intersection = selected_words.intersection(stored_words)
                overlap_percentage = len(intersection) / len(selected_words.union(stored_words))
                print(f"Word overlap: {overlap_percentage:.2%}")

if __name__ == "__main__":
    test_assertion_matching()
