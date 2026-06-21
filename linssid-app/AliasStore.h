#ifndef _ALIASSTORE_H
#define _ALIASSTORE_H

#include <map>
#include <string>

// Persistent store mapping a BSSID (MAC address) to a user-defined alias.
// File format: one "<MAC>=<alias>" per line (split on the first '='),
// matching the plain-text style used by DataProxyModel and PrefsHandler.
class AliasStore {
public:
    // Returns the alias for the given MAC, or an empty string if none is set.
    std::string lookup(const std::string& mac) const;

    // Sets the alias for the given MAC. An empty alias removes the entry.
    void set(const std::string& mac, const std::string& alias);

    void load(const std::string& file);
    void save(const std::string& file) const;

private:
    std::map<std::string, std::string> aliases_;
};

#endif /* _ALIASSTORE_H */
