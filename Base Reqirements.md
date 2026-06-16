Alarm Clock Requirements:
1. Add Alarm.
2. List Alarm.
3. Remove Alarm.
4. Alarm.

1. Add alarm:
    1. I want user to put time in 24 hours format. I am expecting hours:minute:second (13:50:30) | hours:minute (13:50).
    2. User should be able to give timezone if they pass empty timezone then apply local timezone.
    3. I need to validate the inputs For both time and timezone provided by user. If it's match then alarm will be set else it will print message invalid params. And ask again to provide the nessary info from user.
2. List alarm:
    1. List of alarm set.

3. Remove alarm:
    1. Simply remote the alarm id pass by user.
    2. If id is not valid then I want to print a message stating that the alarm does not exist. something like that.

4. Alarm:
    1. It should print a message stating that set time is up. or something more clear message.
    2. It should also ring a sound. If the sound package is missing then miessage will be enough.