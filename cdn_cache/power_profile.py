import math


class power_profile:

    def __init__(self, idle_w: int = 400):
        # Number of actively handled request
        self.__c_act_req_hand = 0

        # Consumption (w)
        self.__idle_w = idle_w  # 400 w constant
        self.__act_w = 0

        # Load (%)
        self.__act_load_perc = 0
        self.__calc_n()

    def __calc_n(self):
        # 16250 / 1.68 = 9672.61 . max number of requests can be handled paralell -- NEED 80% Threshold!!!!

        cur_load_MB = self.__c_act_req_hand * 1.68

        _n = math.ceil((cur_load_MB /1.625))  # 103,38 --> 104
        self.__act_load_perc =  round((_n) / 100,2)
        self.__act_w = self.__idle_w + self.__act_load_perc * 250 /100

    def inc_act_req_num(self):
        if self.__c_act_req_hand < 9672:
            self.__c_act_req_hand += 1
            self.__calc_n()


    def dec_act_req_num(self):
        if self.__c_act_req_hand > 1:
            self.__c_act_req_hand -= 1
            self.__calc_n()


    def get_act_cons_w(self):
        return self.__act_w


    def get_act_load_perc(self):
        return self.__act_load_perc

    # Tamás' discussion 23.09.2025.
    # Theoretical max throughput of networkcard 130Gbps = 16,25 GByte/s = 16250 MByte/s
    # IDLE consumption = constant 400W (ventil = 200w constant + other system components) with no datatransfer
    # increment (load dependent) is linear between 400w --> 650W
    #                                               0%  --> 100%

    # Let's assume that the throughput speed is stepwise depending on the amount of requested data

    #   separate speed and load for 10000 different pieces.

    #   (n-1) x 1,625 Mb < x <= (n) x 1,625 Mb MB - x is data request in MB and  n /in [0,...,10000]:
    #   speed:   (n) x 1,625 Mb MB/s
    #   load:  n/100 (%)

    #   1 chunk is 1,92 s long - Typical HD film size 7Mbit / sec --> 7MBit / 8 *1,92 = 1,68 Mb size
    #   1 chunk 1,92 s --> 1,68 MB --> 0,00168 GB --> 0,01344 Gbit (96,72db)
