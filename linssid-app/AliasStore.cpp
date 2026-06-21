#include "AliasStore.h"
#include "Logger.h"
#include "Utils.h"
#include <fstream>
#include <sys/stat.h>
#include <sys/types.h>
#include <pwd.h>
#include <unistd.h>

using namespace std;

extern Logger AppLogger;

// @TODO: Should do something about these extern...
extern struct passwd *realUser;

string AliasStore::lookup(const string& mac) const
{
    auto it = aliases_.find(mac);
    return (it != aliases_.end()) ? it->second : string();
}

void AliasStore::set(const string& mac, const string& alias)
{
    if (alias.empty()) aliases_.erase(mac);
    else aliases_[mac] = alias;
}

void AliasStore::load(const string& file)
{
    InfoLog(AppLogger) << "Load aliases from " << file << endl;
    ifstream in;
    in.open(file, ios::in);
    if (!in.is_open()) { // no alias file yet, nothing to load
        InfoLog(AppLogger) << "Alias file doesn't exist, none loaded" << endl;
        return;
    }
    string line;
    while (getline(in, line)) {
        // split on the first '=' so the alias itself may contain '='
        auto pos = line.find('=');
        if (pos == string::npos) continue;
        if (pos + 1 >= line.length()) continue;
        string mac = line.substr(0, pos);
        string alias = line.substr(pos + 1);
        if (!mac.empty() && !alias.empty()) aliases_[mac] = alias;
    }
    in.close();
}

void AliasStore::save(const string& file) const
{
    InfoLog(AppLogger) << "Save aliases to " << file << endl;
    ofstream out;
    out.open(file, ios::out);
    Utils::waste(chown(file.c_str(), realUser->pw_uid, realUser->pw_gid));
    chmod(file.c_str(), 00644);
    for (const auto& kv : aliases_) {
        out << kv.first << "=" << kv.second << endl;
    }
    out.close();
}
