src=open("musD.py").read();a=src.index("b=\"instr");c=src.index("for k,(q,d,bpm)")
new='''b="instrumental cinematic film score, no vocals, organic acoustic recording, South Indian, "
C={"N1":(b+"sorrowful solo bamboo flute over low cello drone, lonely night, sparse, slow, heartbreaking",28,60),
"N2":(b+"devotional and hopeful, tanpura drone, gentle veena melody, soft temple bells, light mridangam pulse slowly building, determination",42,76),
"N3":(b+"tender veena and bamboo flute, then warm swelling strings, joyful emotional finale, gentle resolved ending",44,72)}
'''
src=src[:a]+new+src[c:].replace('int(k[1])*37+5','int(k[1])*41+7').replace('f"mus{k}.wav"','f"m2/{k}.wav"')
exec(src)
