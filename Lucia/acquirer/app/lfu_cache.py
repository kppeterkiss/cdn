class lfu_cache:
    def __init__(self, capacity: int):
        self.max_capacity = capacity
        self.key_to_freq = {} 
        self.key_to_content = {}
#Returns the removed content or none to save later to disk
    def put_content(self, key: str, content:str):
        removed_content = None
        if(self.max_capacity < len(self.key_to_freq)):
            print("L1: Error - more elements than max capacity")
        if(self.max_capacity <= len(self.key_to_freq)):
            min_freq = None
            kk = ""
            for k, v in self.key_to_freq.items():
                if(min_freq == None or v < min_freq ):
                    min_freq = v
                    kk = k
            self.key_to_freq.pop(kk) 
            popped_content = self.key_to_content.pop(kk)
            removed_content = (kk, popped_content)
            print(f"L1: Removed this file {kk} from cache because of {min_freq}.")  
        self.key_to_content[key] = content
        self.key_to_freq[key] = 1
        print(f"L1: Added this file {key} to cache.")    
        return removed_content

    def get_content(self, key: str):
        try:
            self.key_to_freq[key] += 1
            return self.key_to_content[key]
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