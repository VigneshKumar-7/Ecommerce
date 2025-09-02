import smtplib
from email.message import EmailMessage
def sendmail(to,body,subject):
    server=smtplib.SMTP_SSL('smtp.gmail.com',465)
    server.login('vigneshkumarnaram7@gmail.com','gmxy quvx wpmg amud')
    msg=EmailMessage()
    msg['FROM']='vigneshkumarnaram7@gmail.com'
    msg['TO']=to
    msg['SUBJECT']=subject
    msg.set_content(body)
    server.send_message(msg)
    server.close()
