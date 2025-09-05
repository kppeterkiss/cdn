import json
import os

class lfu_cache_disk:
    def __init__(self, capacity: int):
        self.max_capacity = capacity
        self.key_to_freq = {} 

    def put_content(self, key: str, content:str):
        if(self.max_capacity < len(self.key_to_freq)):
            print("L2: Error - more elements than max capacity")
        if(self.max_capacity <= len(self.key_to_freq)):
            min_freq = None
            kk = ""
            for k, v in self.key_to_freq.items():
                if(min_freq == None or v < min_freq ):
                    min_freq = v
                    kk = k
            self.key_to_freq.pop(kk) 
            os.remove(f"/cache_disk/{kk}")
            print(f"L2: Removed this file {kk} from cache disk because of {min_freq}.")

        with open(f"/cache_disk/{key}", "w") as f:
            f.write(str(content))
            f.close()  
        self.key_to_freq[key] = 1
        print(f"L2: Added this file {key} to cache disk.")    
               
    def get_content(self, key: str):
        try:
            self.key_to_freq[key] += 1
            with open(f"/cache_disk/{key}", "r") as f:
                content = f.read()
                f.close()
            return content
        except KeyError:
            return None
    
    def get_fequency(self, key:str):
        return self.key_to_freq[key]


#chche = lfu_cache_disk(2)
#chche.put_content("a.json", "aaaaa")
#chche.put_content("b.json", "bbb")
#chche.get_content("b.json")
#chche.put_content("c.json", "c")
#print(chche.get_content("a.json"), chche.get_content("b.json"), chche.get_content("c.json"))
