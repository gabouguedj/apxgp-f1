import sys
from google.protobuf import descriptor_pb2, descriptor_pool, message_factory, json_format
fs = descriptor_pb2.FileDescriptorSet(); fs.ParseFromString(open("acevo_descripteurs.pb","rb").read())
pool = descriptor_pool.DescriptorPool()
byname = {f.name: f for f in fs.file}
added = set()
def add(n):
    if n in added or n not in byname: return
    for d in byname[n].dependency: add(d)
    pool.Add(byname[n]); added.add(n)
for n in byname: add(n)
def decode(path, msgname):
    cls = message_factory.GetMessageClass(pool.FindMessageTypeByName(msgname))
    m = cls(); m.ParseFromString(open(path,"rb").read()); return m
if __name__ == "__main__":
    m = decode(sys.argv[1], sys.argv[2])
    print(json_format.MessageToJson(m, preserving_proto_field_name=True))
