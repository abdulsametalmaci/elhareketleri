import serial.tools.list_ports as lp

ports = list(lp.comports())
if not ports:
    print('No ports')
else:
    for p in ports:
        print('DEVICE:', p.device)
        print('DESC :', p.description)
        print('MANUF:', getattr(p, 'manufacturer', None))
        print('VID  :', getattr(p, 'vid', None))
        print('PID  :', getattr(p, 'pid', None))
        print('HWID :', p.hwid)
        print('---')
