from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from datetime import datetime
from typing import Dict
import os

class ReportGenerator:
    """
    PDF Report Generation for Analysis Results
    """
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._create_custom_styles()
    
    def _create_custom_styles(self):
        """Create custom paragraph styles"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#000000'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=12,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#333333'),
            spaceAfter=6,
            leading=14
        ))
        
        self.styles.add(ParagraphStyle(
            name='Verdict',
            parent=self.styles['Normal'],
            fontSize=14,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=6,
            fontName='Helvetica-Bold',
            alignment=TA_CENTER
        ))
    
    def generate_pdf(self, results: Dict, report_id: str) -> str:
        """
        Generate PDF report from analysis results
        Returns the path to the generated PDF
        """
        # Create reports directory if it doesn't exist
        os.makedirs("reports", exist_ok=True)
        
        filename = f"reports/{report_id}.pdf"
        doc = SimpleDocTemplate(filename, pagesize=letter)
        story = []
        
        # Title
        story.append(Paragraph("OpenCheckAI Analysis Report", self.styles['CustomTitle']))
        story.append(Spacer(1, 0.3 * inch))
        
        # Document Information
        story.append(Paragraph("Document Information", self.styles['CustomHeading']))
        
        doc_info_data = [
            ['Student Name:', results.get('student_name', 'N/A')],
            ['Document:', results.get('filename', 'N/A')],
            ['Submission Date:', self._format_date(results.get('submission_date', ''))],
            ['Word Count:', str(results.get('word_count', 0))],
            ['Report ID:', results.get('report_id', 'N/A')]
        ]
        
        doc_info_table = Table(doc_info_data, colWidths=[2*inch, 4*inch])
        doc_info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
        ]))
        
        story.append(doc_info_table)
        story.append(Spacer(1, 0.5 * inch))
        
        # AI Detection Results
        if 'ai_detection' in results:
            ai_data = results['ai_detection']
            
            story.append(Paragraph("AI Content Detection", self.styles['CustomHeading']))
            story.append(Spacer(1, 0.1 * inch))
            
            # AI Score and Verdict
            ai_prob = ai_data.get('overall_ai_probability', 0)
            verdict = ai_data.get('verdict', 'Unknown')
            verdict_color = self._get_verdict_color(verdict)
            
            ai_summary_data = [
                ['AI Probability:', f"{ai_prob}%"],
                ['Verdict:', verdict],
                ['Total Sentences:', str(ai_data.get('total_sentences', 0))],
                ['AI-Likely Sentences:', str(ai_data.get('ai_likely_sentences', 0))]
            ]
            
            ai_summary_table = Table(ai_summary_data, colWidths=[2*inch, 4*inch])
            ai_summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
                ('BACKGROUND', (1, 1), (1, 1), verdict_color),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('PADDING', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
            ]))
            
            story.append(ai_summary_table)
            story.append(Spacer(1, 0.2 * inch))
            
            # AI Metrics
            if 'metrics' in ai_data:
                metrics = ai_data['metrics']
                
                story.append(Paragraph("Detection Metrics", self.styles['CustomBody']))
                
                metrics_data = [
                    ['Metric', 'Value', 'Description'],
                    ['Perplexity', str(metrics.get('perplexity', 'N/A')), 'Text predictability'],
                    ['Burstiness', str(metrics.get('burstiness', 'N/A')), 'Sentence length variation'],
                    ['Entropy', str(metrics.get('entropy', 'N/A')), 'Word randomness']
                ]
                
                metrics_table = Table(metrics_data, colWidths=[1.5*inch, 1.5*inch, 3*inch])
                metrics_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a1a')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 11),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
                ]))
                
                story.append(metrics_table)
            
            story.append(Spacer(1, 0.5 * inch))
        
        # Plagiarism Detection Results
        if 'plagiarism_detection' in results:
            plag_data = results['plagiarism_detection']
            
            story.append(Paragraph("Plagiarism Detection", self.styles['CustomHeading']))
            story.append(Spacer(1, 0.1 * inch))
            
            plag_percentage = plag_data.get('overall_plagiarism_percentage', 0)
            sources_found = plag_data.get('sources_found', 0)
            
            plag_summary_data = [
                ['Plagiarism Percentage:', f"{plag_percentage}%"],
                ['Sources Found:', str(sources_found)],
                ['Sentences Checked:', str(plag_data.get('total_sentences_checked', 0))]
            ]
            
            plag_summary_table = Table(plag_summary_data, colWidths=[2*inch, 4*inch])
            plag_summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('PADDING', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
            ]))
            
            story.append(plag_summary_table)
            story.append(Spacer(1, 0.2 * inch))
            
            # Matched Sources
            if 'matches' in plag_data and plag_data['matches']:
                story.append(Paragraph("Matched Sources", self.styles['CustomBody']))
                
                matches_data = [['Source', 'Similarity', 'Sentences']]
                
                for match in plag_data['matches'][:5]:  # Top 5 matches
                    matches_data.append([
                        match.get('source', 'Unknown'),
                        f"{match.get('similarity', 0)}%",
                        str(match.get('matched_sentences', 0))
                    ])
                
                matches_table = Table(matches_data, colWidths=[3*inch, 1.5*inch, 1.5*inch])
                matches_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a1a')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 11),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
                ]))
                
                story.append(matches_table)
        
        # Footer
        story.append(Spacer(1, 0.5 * inch))
        story.append(Paragraph(
            "Generated by OpenCheckAI - Open Source Academic Integrity Detection System",
            self.styles['CustomBody']
        ))
        story.append(Paragraph(
            f"Report generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
            self.styles['CustomBody']
        ))
        
        # Build PDF
        doc.build(story)
        
        return filename
    
    def _format_date(self, date_str: str) -> str:
        """Format ISO date string to readable format"""
        try:
            dt = datetime.fromisoformat(date_str)
            return dt.strftime("%B %d, %Y at %I:%M %p")
        except:
            return date_str
    
    def _get_verdict_color(self, verdict: str):
        """Get color for verdict"""
        colors_map = {
            'Human': colors.HexColor('#10b981'),  # Green
            'Mixed': colors.HexColor('#f59e0b'),   # Amber
            'AI-Generated': colors.HexColor('#ef4444')  # Red
        }
        return colors_map.get(verdict, colors.grey)
