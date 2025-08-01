"""Create a sample PDF for testing"""

try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    
    def create_sample_pdf():
        filename = "sample_ai_document.pdf"
        c = canvas.Canvas(filename, pagesize=letter)
        
        # Page 1
        c.drawString(100, 750, "Artificial Intelligence Overview")
        c.drawString(100, 720, "")
        c.drawString(100, 700, "Artificial Intelligence (AI) refers to the simulation of human intelligence")
        c.drawString(100, 680, "in machines that are programmed to think and learn like humans.")
        c.drawString(100, 660, "")
        c.drawString(100, 640, "Types of AI:")
        c.drawString(120, 620, "1. Narrow AI - Designed for specific tasks")
        c.drawString(120, 600, "2. General AI - Human-level intelligence across domains")
        c.drawString(120, 580, "3. Super AI - Exceeds human intelligence")
        c.drawString(100, 560, "")
        c.drawString(100, 540, "Key Technologies:")
        c.drawString(120, 520, "- Machine Learning")
        c.drawString(120, 500, "- Natural Language Processing")
        c.drawString(120, 480, "- Computer Vision")
        c.drawString(120, 460, "- Robotics")
        
        c.showPage()
        
        # Page 2
        c.drawString(100, 750, "AI Applications")
        c.drawString(100, 720, "")
        c.drawString(100, 700, "Healthcare:")
        c.drawString(120, 680, "- Medical diagnosis and imaging")
        c.drawString(120, 660, "- Drug discovery and development")
        c.drawString(120, 640, "- Personalized treatment plans")
        c.drawString(100, 620, "")
        c.drawString(100, 600, "Transportation:")
        c.drawString(120, 580, "- Autonomous vehicles")
        c.drawString(120, 560, "- Traffic optimization")
        c.drawString(120, 540, "- Route planning")
        c.drawString(100, 520, "")
        c.drawString(100, 500, "Finance:")
        c.drawString(120, 480, "- Fraud detection")
        c.drawString(120, 460, "- Algorithmic trading")
        c.drawString(120, 440, "- Risk assessment")
        
        c.save()
        print(f"Created {filename}")
        return filename
    
    if __name__ == "__main__":
        create_sample_pdf()
        
except ImportError:
    print("reportlab not available. Creating a simple text file instead.")
    
    # Create a text file that looks like PDF content
    content = """Artificial Intelligence Overview

Artificial Intelligence (AI) refers to the simulation of human intelligence
in machines that are programmed to think and learn like humans.

Types of AI:
1. Narrow AI - Designed for specific tasks
2. General AI - Human-level intelligence across domains  
3. Super AI - Exceeds human intelligence

Key Technologies:
- Machine Learning
- Natural Language Processing
- Computer Vision
- Robotics

AI Applications

Healthcare:
- Medical diagnosis and imaging
- Drug discovery and development
- Personalized treatment plans

Transportation:
- Autonomous vehicles
- Traffic optimization
- Route planning

Finance:
- Fraud detection
- Algorithmic trading
- Risk assessment"""

    with open("sample_ai_document.txt", "w") as f:
        f.write(content)
    
    print("Created sample_ai_document.txt (PDF creation requires reportlab)")