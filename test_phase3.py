#!/usr/bin/env python
"""
Test script for Phase 3: RAG Retrieval
"""

import sys
sys.path.insert(0, '.')

from modules.rag import load_documents, build_index, retrieve

# Test 3a: Load documents
print('=== Test 3a: Loading documents ===')
documents = load_documents('data/documents')
print(f'Loaded {len(documents)} documents')
for i, doc in enumerate(documents, 1):
    print(f'  Doc {i}: {doc[:80]}...')

# Test 3b: Build index
print('\n=== Test 3b: Building index ===')
index, docs = build_index(documents)
print(f'Index created successfully')

# Test 3c: Retrieve
print('\n=== Test 3c: Retrieving documents ===')
query = 'Eiffel Tower'
print(f'Query: "{query}"')
results = retrieve(query, index, docs, top_k=3)
print(f'Retrieved {len(results)} document(s):')
for i, result in enumerate(results, 1):
    print(f'  Result {i}: {result[:100]}...')

print('\n=== Phase 3 Tests Passed ===')
