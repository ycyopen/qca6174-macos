#include <cassert>
#include <cstring>
#include "Ath10kPayload.hpp"
int main(){
 const auto &f=Ath10kPayload::selectProfile(0x168c,0x003e,0x105b,0xe0a2,10);
 const auto &d=Ath10kPayload::selectProfile(0x168c,0x003e,0x1028,0x0310,10);
 const auto &l=Ath10kPayload::selectProfile(0x168c,0x003e,0x11ad,0x0807,10);
 assert(f.available && d.available && l.available);
 assert(!std::strcmp(f.kBoardSHA256,"294405b80e9e469422244d2da0b1f6fa6b92f1448d82a509edef806a75ad5652"));
 assert(std::strcmp(f.kBoardSHA256,d.kBoardSHA256) && std::strcmp(f.kBoardSHA256,l.kBoardSHA256));
 assert(f.kBoardSize==8124 && f.kFirmware==d.kFirmware && f.kOTP==d.kOTP);
 assert(f.matchesTarget(0x05030000u,8,12));
 assert(!Ath10kPayload::selectProfile(0x168c,0x003e,0x105b,0xe0a2,9).available);
 assert(!Ath10kPayload::selectProfile(0x168c,0x003e,0x105b,0xe0a3,10).available);
 assert(!Ath10kPayload::selectProfile(0x168c,0x0042,0x105b,0xe0a2,10).available);
 assert(!Ath10kPayload::selectProfile(0x8086,0x003e,0x105b,0xe0a2,10).available);
}
