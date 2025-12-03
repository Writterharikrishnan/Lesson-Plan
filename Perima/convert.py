import os
import win32com.client as win32

# Your specific paths
folder_path = r"D:\Projects\Perima"
doc_file = "ACD02-LP.doc"
docx_file = "ACD02-LP.docx"

full_doc_path = os.path.join(folder_path, doc_file)
full_docx_path = os.path.join(folder_path, docx_file)

# Open Word in the background
word = win32.gencache.EnsureDispatch('Word.Application')
doc = word.Documents.Open(full_doc_path)

# Save as .docx (FileFormat 16 is the code for .docx)
doc.SaveAs(full_docx_path, FileFormat=16)
doc.Close()
word.Quit()

print(f"Converted successfully! You now have: {full_docx_path}")