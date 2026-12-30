from abc import ABC, abstractmethod 

class Strategy(ABC):

    @abstractmethod
    def generate_signals(self,data) :
        """
        Takes price data, returns a Series of signals:
        1 = buy, -1 = sell, 0 = hold
        """ 
        pass

