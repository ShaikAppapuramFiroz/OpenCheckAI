"""
Script to set up initial corpus with sample academic texts
Run this to populate the reference corpus
"""

import os
import requests

def setup_corpus():
    print("=" * 60)
    print("Setting up Reference Corpus")
    print("=" * 60)
    print()
    
    # Create corpus directory
    os.makedirs("corpus", exist_ok=True)
    
    # Sample academic texts
    sample_texts = {
        "machine_learning_basics.txt": """
Machine learning is a subset of artificial intelligence that focuses on the development 
of algorithms and statistical models that enable computers to improve their performance 
on a specific task through experience. The field encompasses various approaches including 
supervised learning, unsupervised learning, and reinforcement learning. In supervised 
learning, algorithms learn from labeled training data to make predictions or decisions. 
Unsupervised learning involves finding patterns in unlabeled data. Reinforcement learning 
focuses on training agents to make sequential decisions through rewards and penalties.
        """,
        
        "climate_change.txt": """
Climate change refers to long-term shifts in global temperatures and weather patterns. 
While climate change is a natural phenomenon, scientific evidence indicates that human 
activities have been the dominant cause of warming since the mid-20th century. The 
burning of fossil fuels releases greenhouse gases that trap heat in the atmosphere. 
These gases include carbon dioxide, methane, and nitrous oxide. The consequences of 
climate change include rising sea levels, more frequent extreme weather events, and 
disruptions to ecosystems and biodiversity.
        """,
        
        "software_engineering.txt": """
Software engineering is the systematic application of engineering principles to software 
development. It encompasses the entire software development lifecycle, including 
requirements analysis, design, implementation, testing, and maintenance. Modern software 
engineering practices emphasize agile methodologies, continuous integration and deployment, 
and collaborative development approaches. Version control systems, automated testing, and 
code review processes are essential tools for maintaining code quality and enabling team 
collaboration.
        """,
        
        "neural_networks.txt": """
Neural networks are computing systems inspired by biological neural networks in animal 
brains. They consist of interconnected nodes or neurons organized in layers. Deep neural 
networks contain multiple hidden layers between input and output layers, enabling them 
to learn complex patterns. Convolutional neural networks excel at image processing tasks, 
while recurrent neural networks are effective for sequential data like text and time 
series. Training neural networks involves adjusting connection weights through 
backpropagation and gradient descent optimization.
        """,
        
        "data_structures.txt": """
Data structures are fundamental concepts in computer science that define how data is 
organized, stored, and manipulated. Common data structures include arrays, linked lists, 
stacks, queues, trees, and graphs. Arrays provide constant-time access to elements but 
have fixed size. Linked lists offer dynamic size but require sequential access. Hash 
tables enable fast lookups through key-value pairs. Trees organize data hierarchically, 
with binary search trees providing efficient searching and sorting capabilities.
        """
    }
    
    print("Creating sample corpus documents...")
    for filename, content in sample_texts.items():
        filepath = os.path.join("corpus", filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content.strip())
        print(f"✓ Created {filename}")
    
    print()
    print("=" * 60)
    print(f"Corpus setup complete! Created {len(sample_texts)} documents.")
    print("You can add more documents to the corpus/ directory.")
    print("=" * 60)

if __name__ == "__main__":
    setup_corpus()
